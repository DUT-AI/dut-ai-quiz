import { ProtectedRoute } from "@/components/providers/protected-route";
import { DocumentPreview } from "@/features/questions/components/document-preview";

export default function DocumentImportPage() {
  return (
    <ProtectedRoute allowedRoles={["ADMIN", "EDUCATOR"]}>
      <main className="mx-auto max-w-5xl space-y-6 py-6">
        <h1 className="text-3xl font-black text-dark-blue dark:text-white">Nhập câu hỏi từ tài liệu</h1>
        <DocumentPreview />
      </main>
    </ProtectedRoute>
  );
}
