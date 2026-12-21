import {
  useQuery,
  useMutation,
  useQueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { useEffect } from "react";
import { apiGet, apiPost, apiPatch, apiClient } from "@/lib/api";
import {
  HackathonSchema,
  type Hackathon,
  HackathonRegistrationSchema,
  type HackathonRegistration,
  type RegistrationStatus,
  HackathonTaskSchema,
  type HackathonTask,
  HackathonTeamSchema,
  type HackathonTeam,
  HackathonSubmissionSchema,
  type HackathonSubmission,
  PresignSubmitOutSchema,
  type PresignSubmitOut,
} from "./types";
import { z } from "zod";
import { API_BASE } from "@/lib/config";

type ExtraQueryOptions<TData> = Omit<
  UseQueryOptions<TData, Error, TData>,
  "queryKey" | "queryFn"
>;

export interface HackathonRegistrationStatusResponse {
  is_registered: boolean;
  registration: HackathonRegistration | null;
  team: HackathonTeam | null;
}

export interface HackathonLeaderboardEntry {
  rank: number;
  participant_id: string;
  participant_type: "team" | "individual" | string;
  team_id?: string | null;
  user_id?: number | null;
  task_scores?: Record<string, number | null>;
  total_inference_time?: number | null;
  total_score: number;
  latest_submission_time?: string | null;
}

export function useHackathons(options?: ExtraQueryOptions<Hackathon[]>) {
  return useQuery<Hackathon[]>({
    queryKey: ["hackathons"],
    queryFn: () => apiGet<Hackathon[]>("/api/v1/hackathons", z.array(HackathonSchema)),
    staleTime: 60_000,
    ...options,
  });
}

export function useHackathon(id: string, options?: ExtraQueryOptions<Hackathon>) {
  return useQuery<Hackathon>({
    queryKey: ["hackathons", id],
    queryFn: () => apiGet<Hackathon>(`/api/v1/hackathons/${id}`, HackathonSchema),
    staleTime: 60_000,
    enabled: !!id,
    ...options,
  });
}

export function useCreateHackathon() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Omit<Hackathon, "id" | "created_by">) =>
      apiPost<Hackathon>("/api/v1/hackathons", body, HackathonSchema),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["hackathons"] }),
  });
}

export function useUpdateHackathon(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Partial<Omit<Hackathon, "id" | "created_by">>) =>
      apiPatch<Hackathon>(`/api/v1/hackathons/${id}`, body, HackathonSchema),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hackathons"] });
      qc.invalidateQueries({ queryKey: ["hackathons", id] });
    },
  });
}

export function useDeleteHackathon() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) =>
      apiClient.delete(`/api/v1/hackathons/${id}`).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["hackathons"] }),
  });
}

export function useHackathonRegistrationStatus(
  hackathonId: string,
  options?: ExtraQueryOptions<HackathonRegistrationStatusResponse>
) {
  return useQuery<HackathonRegistrationStatusResponse>({
    queryKey: ["hackathons", hackathonId, "registration-status"],
    queryFn: () =>
      apiGet<HackathonRegistrationStatusResponse>(
        `/api/v1/hackathons/${hackathonId}/registration/status`
      ),
    staleTime: 5_000,
    enabled: !!hackathonId,
    ...options,
  });
}

export function useRegisterIndividual(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiPost<HackathonRegistration>(
        `/api/v1/hackathons/${hackathonId}/register/individual`,
        {},
        HackathonRegistrationSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useCreateTeam(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string }) =>
      apiPost<HackathonTeam>(
        `/api/v1/hackathons/${hackathonId}/register/team/create`,
        body,
        HackathonTeamSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useJoinTeam(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { code: string }) =>
      apiPost<HackathonTeam>(
        `/api/v1/hackathons/${hackathonId}/register/team/join`,
        body,
        HackathonTeamSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useLeaveTeam(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { new_leader_id?: number | null }) =>
      apiPost<unknown>(`/api/v1/hackathons/${hackathonId}/register/team/leave`, body),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useCancelRegistration(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () =>
      apiClient
        .delete<unknown>(`/api/v1/hackathons/${hackathonId}/register/cancel`)
        .then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useHackathonRegistrations(
  hackathonId: string,
  options?: ExtraQueryOptions<HackathonRegistration[]>
) {
  return useQuery<HackathonRegistration[]>({
    queryKey: ["hackathons", hackathonId, "registrations"],
    queryFn: () =>
      apiGet<HackathonRegistration[]>(
        `/api/v1/hackathons/${hackathonId}/registrations`,
        z.array(HackathonRegistrationSchema)
      ),
    staleTime: 30_000,
    enabled: !!hackathonId,
    ...options,
  });
}

export function useReviewRegistration(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      registrationId,
      body,
    }: {
      registrationId: string;
      body: { status: RegistrationStatus; rejection_reason?: string | null };
    }) =>
      apiPost<HackathonRegistration>(
        `/api/v1/hackathons/${hackathonId}/registrations/${registrationId}/review`,
        body,
        HackathonRegistrationSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hackathons", hackathonId, "registrations"] });
      qc.invalidateQueries({
        queryKey: ["hackathons", hackathonId, "registration-status"],
      });
    },
  });
}

export function useHackathonTasks(
  hackathonId: string,
  options?: ExtraQueryOptions<HackathonTask[]>
) {
  return useQuery<HackathonTask[]>({
    queryKey: ["hackathons", hackathonId, "tasks"],
    queryFn: () =>
      apiGet<HackathonTask[]>(
        `/api/v1/hackathons/${hackathonId}/tasks`,
        z.array(HackathonTaskSchema)
      ),
    staleTime: 30_000,
    enabled: !!hackathonId,
    ...options,
  });
}

export function useCreateHackathonTask(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (
      body: Omit<HackathonTask, "id" | "hackathon_id" | "created_at" | "updated_at">
    ) =>
      apiPost<HackathonTask>(
        `/api/v1/hackathons/${hackathonId}/tasks`,
        body,
        HackathonTaskSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hackathons", hackathonId, "tasks"] });
    },
  });
}

export function useUpdateHackathonTask(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      taskId,
      body,
    }: {
      taskId: string;
      body: Partial<
        Omit<HackathonTask, "id" | "hackathon_id" | "created_at" | "updated_at">
      >;
    }) =>
      apiPatch<HackathonTask>(
        `/api/v1/hackathons/${hackathonId}/tasks/${taskId}`,
        body,
        HackathonTaskSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hackathons", hackathonId, "tasks"] });
    },
  });
}

export function useDeleteHackathonTask(hackathonId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) =>
      apiClient
        .delete<unknown>(`/api/v1/hackathons/${hackathonId}/tasks/${taskId}`)
        .then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["hackathons", hackathonId, "tasks"] });
    },
  });
}

/** Upload a single file directly to S3 using a presigned PUT URL, tracking progress in real-time. */
function uploadFileToS3WithProgress(
  presignedUrl: string,
  file: File,
  onProgress: (loaded: number, total: number) => void
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", presignedUrl, true);
    xhr.setRequestHeader("Content-Type", "application/octet-stream");

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        onProgress(event.loaded, event.total);
      }
    };

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve();
      } else {
        reject(new Error(`S3 upload failed: HTTP ${xhr.status}`));
      }
    };

    xhr.onerror = () => reject(new Error("Lỗi kết nối mạng khi tải lên S3"));
    xhr.send(file);
  });
}

interface SubmitTaskInput {
  scriptFile: File;
  modelFile: File | null;
  onProgress: (phase: "script" | "model" | "commit", loaded: number, total: number) => void;
}

export function useSubmitTask(taskId: string) {
  const qc = useQueryClient();
  return useMutation<HackathonSubmission, Error, SubmitTaskInput>({
    mutationFn: async ({ scriptFile, modelFile, onProgress }) => {
      const presign = await apiPost<PresignSubmitOut>(
        `/api/v1/hackathons/tasks/${taskId}/presign-submit`,
        {
          script_filename: scriptFile.name,
          model_filename: modelFile?.name ?? null,
        },
        PresignSubmitOutSchema
      );

      await uploadFileToS3WithProgress(
        presign.script.upload_url,
        scriptFile,
        (loaded, total) => {
          onProgress("script", loaded, total);
        }
      );

      if (modelFile && presign.model) {
        await uploadFileToS3WithProgress(
          presign.model.upload_url,
          modelFile,
          (loaded, total) => {
            onProgress("model", loaded, total);
          }
        );
      }

      onProgress("commit", 0, 0);
      return apiPost<HackathonSubmission>(
        `/api/v1/hackathons/tasks/${taskId}/submit`,
        {
          submission_id: presign.submission_id,
        },
        HackathonSubmissionSchema
      );
    },
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", "tasks", taskId, "submissions"],
      });
    },
  });
}

export function useSubmissions(
  taskId: string,
  options?: ExtraQueryOptions<HackathonSubmission[]>
) {
  return useQuery<HackathonSubmission[]>({
    queryKey: ["hackathons", "tasks", taskId, "submissions"],
    queryFn: () =>
      apiGet<HackathonSubmission[]>(
        `/api/v1/hackathons/tasks/${taskId}/submissions`,
        z.array(HackathonSubmissionSchema)
      ),
    staleTime: 5_000,
    refetchInterval: 3_000,
    refetchIntervalInBackground: false,
    enabled: !!taskId,
    ...options,
  });
}

export function useHackathonLeaderboard(hackathonId: string) {
  return useQuery<HackathonLeaderboardEntry[]>({
    queryKey: ["hackathons", hackathonId, "leaderboard"],
    queryFn: () =>
      apiGet<{ leaderboard: HackathonLeaderboardEntry[] }>(
        `/api/v1/hackathons/${hackathonId}/leaderboard`
      ).then((res) => res.leaderboard),
    staleTime: 5_000,
    enabled: !!hackathonId,
  });
}

export function useHackathonSubmissionEvents(hackathonId: string, enabled = true) {
  const qc = useQueryClient();

  useEffect(() => {
    if (!hackathonId || !enabled || typeof window === "undefined") return;

    const url = `${API_BASE}/api/v1/hackathons/${hackathonId}/leaderboard/events`;
    const source = new EventSource(url, { withCredentials: true });

    const handleUpdate = (event: Event) => {
      const message = event as MessageEvent<string>;
      try {
        const payload = JSON.parse(message.data) as {
          leaderboard?: HackathonLeaderboardEntry[];
        };
        qc.setQueryData(
          ["hackathons", hackathonId, "leaderboard"],
          payload.leaderboard ?? []
        );
      } catch {
        /* ignore malformed realtime payloads */
      }

      qc.invalidateQueries({
        queryKey: ["hackathons", "tasks"],
      });
    };

    source.addEventListener("hackathon.leaderboard.updated", handleUpdate);

    return () => {
      source.removeEventListener("hackathon.leaderboard.updated", handleUpdate);
      source.close();
    };
  }, [hackathonId, enabled, qc]);
}

export function useCancelSubmission(taskId: string) {
  const qc = useQueryClient();
  return useMutation<HackathonSubmission, Error, string>({
    mutationFn: (submissionId: string) =>
      apiPost<HackathonSubmission>(
        `/api/v1/hackathons/submissions/${submissionId}/cancel`,
        {},
        HackathonSubmissionSchema
      ),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: ["hackathons", "tasks", taskId, "submissions"],
      });
    },
  });
}

export function useSubmissionLogs(
  submissionId: string,
  options?: ExtraQueryOptions<{ logs: string | null }>
) {
  return useQuery<{ logs: string | null }>({
    queryKey: ["submissions", submissionId, "logs"],
    queryFn: () =>
      apiGet<{ logs: string | null }>(
        `/api/v1/hackathons/submissions/${submissionId}/logs`
      ),
    staleTime: 30_000,
    enabled: !!submissionId,
    ...options,
  });
}
