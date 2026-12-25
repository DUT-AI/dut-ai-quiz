import { NextRequest, NextResponse } from "next/server";
import { API_BASE } from "@/lib/config";
import { AppRole, hasAnyRole } from "@/lib/permissions";

const error = (message: string, status: number) => NextResponse.json({ error: message }, { status });

// The browser only talks to the portal. Forward its session to the quiz API
// for authorization, and only the document bytes to the extraction service.
export async function POST(request: NextRequest) {
  const token = request.cookies.get("access_token")?.value;
  if (!token) return error("Vui lòng đăng nhập lại.", 401);
  if (request.headers.get("x-quiz-upload") !== "1") return error("Yêu cầu tải tệp không hợp lệ.", 403);

  try {
    const session = await fetch(`${API_BASE}/api/v1/me`, {
      headers: { Cookie: `access_token=${encodeURIComponent(token)}` },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(15000),
    });
    if (session.status === 401) return error("Phiên đăng nhập đã hết hạn.", 401);
    if (!session.ok) return error("Không thể xác minh quyền nhập câu hỏi.", 503);
    const profile = await session.json();
    if (!profile.is_success || !hasAnyRole(profile.data, [AppRole.EDUCATOR])) {
      return error("Tài khoản chưa có quyền nhập câu hỏi.", 403);
    }
  } catch {
    return error("Không kết nối được dịch vụ xác thực của Quiz.", 503);
  }

  const suffix = request.nextUrl.searchParams.get("type") || "";
  if (![".pdf", ".docx", ".png", ".jpg", ".jpeg"].includes(suffix)) {
    return error("Định dạng tệp chưa được hỗ trợ.", 415);
  }
  if (Number(request.headers.get("content-length")) > 10 * 1024 * 1024) {
    return error("Tệp vượt quá giới hạn 10 MiB.", 413);
  }

  try {
    const url = new URL("/extract", process.env.DOCUMENT_PREVIEW_URL || "http://127.0.0.1:8087");
    url.searchParams.set("type", suffix);
    // Node's streaming fetch requires duplex. The receiver also enforces the
    // size limit for requests without Content-Length.
    const init: RequestInit & { duplex: "half" } = {
      method: "POST", body: request.body, duplex: "half",
      headers: { "X-Quiz-Upload": "1", "Content-Type": "application/octet-stream" },
      signal: AbortSignal.timeout(255000), cache: "no-store", redirect: "error",
    };
    const response = await fetch(url, init);
    return NextResponse.json(await response.json(), {
      status: response.status, headers: { "Cache-Control": "no-store" },
    });
  } catch (err) {
    if (err instanceof Error && err.name === "TimeoutError") {
      return error("Dịch vụ trích xuất phản hồi quá lâu. Hãy thử lại.", 504);
    }
    return error("Web Quiz chưa kết nối được dịch vụ trích xuất tài liệu.", 503);
  }
}
