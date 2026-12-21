"use client";

import React, { useState } from "react";
import { Trophy, Clock, Gamepad2, Maximize2 } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { useGameLeaderboard } from "../queries";
import GameLeaderboardModal from "./game-leaderboard-modal";
import {
  GameLeaderboardPodium,
  GameLeaderboardRetroTable,
  LEADERBOARD_CONTAINER_VARIANTS,
  LEADERBOARD_ROW_VARIANTS,
  LeaderboardAvatar,
  getWarriorDisplayName,
} from "./game-leaderboard-shared";

interface GameLeaderboardProps {
  lessonSlug: string;
  variant?: "retro" | "modern";
}

export default function GameLeaderboard({
  lessonSlug,
  variant = "retro",
}: GameLeaderboardProps) {
  const { data: leaderboard = [], isLoading } = useGameLeaderboard(lessonSlug);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const isModern = variant === "modern";

  if (isLoading) {
    return (
      <div
        className={`flex flex-col items-center justify-center py-12 ${
          isModern ? "font-sans" : "font-mono"
        }`}
      >
        <div
          className={`size-10 border-4 ${
            isModern ? "border-primary" : "border-amber-500"
          } border-t-transparent animate-spin rounded-full mb-4`}
        />
        <span
          className={`text-xs ${
            isModern
              ? "text-gray-navy dark:text-light-blue font-black tracking-wider"
              : "text-zinc-500 dark:text-zinc-400 font-extrabold"
          } animate-pulse`}
        >
          ĐANG TẢI BẢNG XẾP HẠNG...
        </span>
      </div>
    );
  }

  if (!isModern) {
    return <GameLeaderboardRetroTable leaderboard={leaderboard} />;
  }

  const top3 = leaderboard.slice(0, 3);
  const remaining = leaderboard.slice(3);

  return (
    <>
      <div
        onClick={() => setIsModalOpen(true)}
        className="w-full font-sans text-dark-blue dark:text-white flex flex-col h-full relative cursor-pointer group/card py-4 overflow-hidden rounded-3xl"
      >
        {/* Soft aura glow behind leaderboards */}
        <div className="absolute -bottom-24 -right-24 w-64 h-64 bg-indigo-500/10 dark:bg-indigo-500/15 blur-3xl rounded-full pointer-events-none" />

        <div className="flex items-center justify-between border-b border-gray-150/80 dark:border-white/10 pb-3 mb-6 relative z-10">
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2 px-3 py-1.5 bg-indigo-500/10 dark:bg-indigo-500/5 border border-indigo-500/20 rounded-full text-xs font-black tracking-wider text-indigo-600 dark:text-indigo-400 uppercase">
              <Trophy className="w-3.5 h-3.5" />
              <span>BẢNG VÀNG DŨNG SĨ</span>
            </div>
          </div>
          {leaderboard.length > 0 && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                setIsModalOpen(true);
              }}
              className="p-1.5 rounded-xl hover:bg-gray-100 dark:hover:bg-white/10 text-gray-navy dark:text-light-blue transition-colors flex items-center gap-1 group/expand"
              title="Xem bảng vàng đầy đủ"
            >
              <Maximize2 className="size-4 group-hover/expand:scale-110 transition-transform" />
            </button>
          )}
        </div>

        {leaderboard.length === 0 ? (
          <div className="text-center py-12 text-xs text-gray-navy dark:text-light-blue/50 font-bold relative z-10">
            Chưa có dũng sĩ nào ghi danh trên bảng vàng.
          </div>
        ) : (
          <div className="flex flex-col gap-6 relative z-10 flex-1 justify-between">
            <GameLeaderboardPodium top3={top3} variant="card" />

            {remaining.length > 0 ? (
              <motion.div
                variants={LEADERBOARD_CONTAINER_VARIANTS}
                className="flex flex-col gap-2 max-h-[260px] overflow-y-auto pr-1 custom-scrollbar"
              >
                {remaining.map((row, idx) => {
                  const actualRank = idx + 4;
                  return (
                    <motion.div
                      key={row.user_id}
                      variants={LEADERBOARD_ROW_VARIANTS}
                      whileHover={{ scale: 1.01, x: 3 }}
                      className="flex items-center justify-between p-3 bg-white/40 dark:bg-[#1E2A3A]/20 hover:bg-gradient-to-r hover:from-white hover:to-indigo-50/20 dark:hover:from-[#1E2A3A]/40 dark:hover:to-indigo-950/10 rounded-2xl border border-gray-100 dark:border-white/5 hover:border-indigo-500/30 dark:hover:border-indigo-500/20 transition-all text-xs font-semibold"
                    >
                      <div className="flex items-center gap-3">
                        <span className="w-5 text-center font-black text-gray-navy dark:text-light-blue/70">
                          {actualRank}
                        </span>

                        <LeaderboardAvatar
                          src={row.avatar_url}
                          alt={getWarriorDisplayName(row)}
                          className="size-7 border border-gray-150 dark:border-white/10"
                          fallbackClassName="bg-indigo-500/10 dark:bg-indigo-400/5 text-[9px] text-indigo-550 dark:text-indigo-400 font-black"
                        />

                        <span className="truncate max-w-[100px] sm:max-w-none text-dark-blue dark:text-white font-extrabold">
                          {getWarriorDisplayName(row)}
                        </span>
                      </div>

                      <div className="flex items-center gap-3 md:gap-5 text-right font-black">
                        <div className="flex flex-col text-right">
                          <span className="text-indigo-650 dark:text-indigo-400 text-[11px] md:text-xs">
                            {row.final_score.toFixed(0)} PTS
                          </span>
                          <span className="text-[10px] text-amber-500 flex items-center justify-end gap-0.5">
                            🪙 {row.gold}
                          </span>
                        </div>
                        <div className="hidden sm:flex flex-col text-right text-[10px] text-gray-navy dark:text-light-blue/60 font-medium">
                          <span className="flex items-center gap-1">
                            <Clock className="size-3" /> {row.total_time_response.toFixed(1)}s
                          </span>
                          <span className="flex items-center gap-1 justify-end">
                            <Gamepad2 className="size-3" /> {row.attempt_count} lượt
                          </span>
                        </div>
                      </div>
                    </motion.div>
                  );
                })}
              </motion.div>
            ) : (
              top3.length > 0 && (
                <div className="text-center text-[10px] text-gray-navy dark:text-light-blue/40 font-medium py-2">
                  Chỉ các dũng sĩ trên bục vinh quang hiện đang dẫn đầu!
                </div>
              )
            )}
          </div>
        )}
      </div>

      <AnimatePresence>
        {isModalOpen && (
          <GameLeaderboardModal
            lessonSlug={lessonSlug}
            leaderboard={leaderboard}
            onClose={() => setIsModalOpen(false)}
          />
        )}
      </AnimatePresence>
    </>
  );
}
