import { ProtectedRoute } from "@/components/providers/protected-route";
import { ImportQuestionsPanel } from "@/features/questions/components/import-questions-panel";

export default function QuestionImportPage() {
  return (
    <ProtectedRoute allowedRoles={["ADMIN", "EDUCATOR"]}>
      <main className="mx-auto max-w-5xl space-y-6 py-6">
        <ImportQuestionsPanel />
      </main>
    </ProtectedRoute>
  );
}
