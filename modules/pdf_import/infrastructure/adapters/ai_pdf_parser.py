import json
import os
import re
import tempfile
import time
from typing import Any

import opendataloader_pdf
from google import genai
from loguru import logger
from PIL import Image
from pydantic import BaseModel

from core.config import ai_settings
from modules.pdf_import.application.dtos import ParsedQuestionPreview
from modules.pdf_import.domain.interfaces import IPdfParserStrategy
from modules.question_bank.application.dtos import QuestionOptionInDTO


class OptionSchema(BaseModel):
    id: str
    text: str
    is_correct: bool


class QuestionSchema(BaseModel):
    content: str
    options: list[OptionSchema]
    solution: str


class AIPdfParserStrategy(IPdfParserStrategy):
    """V2 Pipeline Strategy using OpenDataLoader + Gemini Multimodal API."""

    async def parse(
        self, pdf_bytes: bytes, password: str | None = None, **kwargs
    ) -> list[ParsedQuestionPreview]:
        job_id = kwargs.get("job_id", "temp_job")

        logger.info(f"[{job_id}] STARTING AI PDF PARSER...")
        total_start_time = time.time()

        with tempfile.TemporaryDirectory() as tmpdir:
            input_pdf = os.path.join(tmpdir, f"{job_id}.pdf")
            with open(input_pdf, "wb") as f:
                f.write(pdf_bytes)

            image_dir = os.path.join(tmpdir, "images")
            os.makedirs(image_dir, exist_ok=True)

            odl_start = time.time()
            opendataloader_pdf.convert(
                input_path=input_pdf,
                output_dir=tmpdir,
                password=password,
                format="markdown",
                image_output="external",
                image_dir=image_dir,
                quiet=True,
            )

            output_md = os.path.join(tmpdir, f"{job_id}.md")
            if os.path.exists(output_md):
                with open(output_md, encoding="utf-8") as f:
                    markdown_text = f.read()
            else:
                markdown_text = ""

            logger.info(
                f"[{job_id}] OpenDataLoader finished in {time.time() - odl_start:.2f}s. Markdown length: {len(markdown_text)} chars."
            )

            gemini_images = []
            if os.path.exists(image_dir):
                for img_file in os.listdir(image_dir):
                    if img_file.lower().endswith((".png", ".jpg", ".jpeg")):
                        img_path = os.path.join(image_dir, img_file)
                        try:
                            img = Image.open(img_path).copy()
                            gemini_images.append(img)
                        except Exception as e:
                            logger.error(
                                f"[{job_id}] Failed to load image for Gemini: {e}"
                            )

            if not markdown_text.strip():
                logger.error(f"[{job_id}] Failed to extract any text!")
                markdown_text = "Failed to extract text."

        api_key = ai_settings.gemini_api_key
        if not api_key:
            logger.warning(
                f"[{job_id}] GEMINI_API_KEY is not set in ai_settings. Skipping AI extraction."
            )
            return []

        try:
            client = genai.Client(api_key=api_key.strip())
            prompt = (
                "You are an expert AI teacher. Extract multiple-choice questions from the following text and images.\n\n"
                "CRITICAL INSTRUCTIONS:\n"
                "1. For each question, extract its content and options. If a question has fewer than 4 options, YOU MUST automatically generate plausible and relevant distractors to ensure there are always exactly 4 options (A, B, C, D).\n"
                "2. Identify the correct answer and mark 'is_correct' as true for it.\n"
                "3. Generate a highly detailed step-by-step solution. The solution MUST:\n"
                "   - Explain the theory and concepts behind the question clearly.\n"
                "   - Show detailed calculation steps if it involves math or logic.\n"
                "   - Explicitly explain WHY the correct option is correct AND WHY the other options are incorrect.\n"
                "   - Connect and relate to other relevant domain knowledge to enrich the student's learning.\n\n"
                "Return a JSON array where each object has: "
                "'content' (string), 'options' (array of exactly 4 objects with 'id' A/B/C/D, 'text' string, 'is_correct' boolean), "
                "and 'solution' (string). "
                f"\n\nText:\n{markdown_text}"
            )

            gemini_contents: list[Any] = [prompt, *gemini_images]
            model_name = "gemma-4-31b-it"

            response = client.models.generate_content(
                model=model_name,
                contents=gemini_contents,
                config=genai.types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=list[QuestionSchema],
                ),
            )

            if not response or not response.text:
                logger.error(f"[{job_id}] AI API returned no response.")
                return []

            raw_text = response.text.strip()
            raw_text = re.sub(
                r"^```(?:json)?|```$", "", raw_text, flags=re.IGNORECASE | re.MULTILINE
            ).strip()
            data = json.loads(raw_text, strict=False)

            questions = []
            for item in data:
                options = [
                    QuestionOptionInDTO(
                        id=opt.get("id"),
                        text=opt.get("text"),
                        is_correct=opt.get("is_correct", False),
                        fixed=False,
                    )
                    for opt in item.get("options", [])
                ]
                questions.append(
                    ParsedQuestionPreview(
                        content=item.get("content", ""),
                        options=options,
                        solution=item.get("solution", ""),
                    )
                )

            logger.info(
                f"[{job_id}] Total time elapsed: {time.time() - total_start_time:.2f}s. Extracted {len(questions)} questions."
            )
            return questions
        except Exception as e:
            logger.error(f"[{job_id}] Gemini API error or parsing failed: {e}")
            return []
