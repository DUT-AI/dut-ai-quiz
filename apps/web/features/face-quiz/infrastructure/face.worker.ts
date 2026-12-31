import { FaceLandmarker, FilesetResolver } from "@mediapipe/tasks-vision";
import type { FaceRequest, FaceResponse } from "../contracts/face-frame";

let landmarker: FaceLandmarker | undefined;
function send(message: FaceResponse) { postMessage(message); }

onmessage = async (event: MessageEvent<FaceRequest>) => {
  const request = event.data;
  try {
    if (request.type === "init") {
      const files = await FilesetResolver.forVisionTasks(request.origin + "/mediapipe/wasm");
      landmarker = await FaceLandmarker.createFromOptions(files, {
        baseOptions: {
          modelAssetPath: request.origin + "/mediapipe/models/face_landmarker.task",
          delegate: "CPU",
        },
        runningMode: "VIDEO",
        numFaces: 2,
        outputFaceBlendshapes: true,
        outputFacialTransformationMatrixes: false,
      });
      send({ type: "ready" });
    } else {
      if (!landmarker) throw new Error("Model chưa sẵn sàng.");
      const start = performance.now();
      const result = landmarker.detectForVideo(request.bitmap, request.capturedAt);
      const faces = result.faceLandmarks.length;
      const scores = faces === 1
        ? Object.fromEntries(result.faceBlendshapes[0]?.categories.map(c => [c.categoryName, c.score]) ?? [])
        : {};
      send({ type: "result", frame: {
        faces, scores, capturedAt: request.capturedAt, inferenceMs: performance.now() - start,
      } });
    }
  } catch (error) {
    send({ type: "error", message: error instanceof Error ? error.message : "Lỗi xử lý khuôn mặt." });
  } finally {
    if (request.type === "frame") request.bitmap.close();
  }
};
