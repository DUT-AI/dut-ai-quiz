"use client";

import React from "react";
import { Crown, Medal, Sparkles, Trophy } from "lucide-react";
import { motion } from "framer-motion";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { cn } from "@/lib/utils";
import type { GameLeaderboardRow } from "../types";

export const LEADERBOARD_CONTAINER_VARIANTS = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.05 },
  },
};

export const LEADERBOARD_ROW_VARIANTS = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

export function getWarriorDisplayName(row: {
  user_id: number;
  username?: string | null;
}): string {
  return row.username || `Dũng Sĩ #${row.user_id}`;
}

interface LeaderboardAvatarProps {
  src?: string | null;
  alt: string;
  fallbackText?: string;
  className?: string;
  imageClassName?: string;
  fallbackClassName?: string;
}

export function LeaderboardAvatar({
  src,
  alt,
  fallbackText = "DS",
  className,
  imageClassName,
  fallbackClassName,
}: LeaderboardAvatarProps) {
  return (
    <Avatar className={cn("after:hidden", className)}>
      {src ? (
        <AvatarImage src={src} alt={alt} className={imageClassName} />
      ) : null}
      <AvatarFallback className={fallbackClassName}>
        {fallbackText}
      </AvatarFallback>
    </Avatar>
  );
}

interface GameLeaderboardPodiumProps {
  top3: GameLeaderboardRow[];
  variant: "card" | "modal";
}

export function GameLeaderboardPodium({
  top3,
  variant,
}: GameLeaderboardPodiumProps) {
  if (top3.length === 0) return null;

  const isModal = variant === "modal";

  return (
    <div className="relative flex items-end justify-center gap-3 md:gap-8 py-6 border-b border-gray-100 dark:border-white/5 pb-8 max-w-xl mx-auto w-full">
      {/* Neon floor and reflection lines */}
      <div className="absolute bottom-[2px] left-[5%] right-[5%] h-[2.5px] bg-gradient-to-r from-transparent via-indigo-500/40 dark:via-indigo-400/40 to-transparent blur-[1px] pointer-events-none" />
      <div className="absolute bottom-0 left-[15%] right-[15%] h-[1px] bg-gradient-to-r from-transparent via-purple-500/25 to-transparent pointer-events-none" />

      {/* 2nd Place (Left - Silver) */}
      <div className="flex flex-col items-center flex-1 max-w-[120px] relative group/pod-item">
        {top3[1] ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.1 }}
            whileHover={isModal ? undefined : { y: -4 }}
            className="flex flex-col items-center text-center w-full"
          >
            <div className="relative mb-2 mt-4">
              <motion.div
                animate={{ y: [0, -3, 0] }}
                transition={{ repeat: Infinity, duration: 2, ease: "easeInOut" }}
                className="absolute -top-6 left-1/2 -translate-x-1/2 text-slate-500 dark:text-slate-300 z-20"
              >
                <Medal className="size-5 md:size-6 fill-slate-100 dark:fill-slate-800 drop-shadow" />
              </motion.div>

              <LeaderboardAvatar
                src={top3[1].avatar_url}
                alt={getWarriorDisplayName(top3[1])}
                fallbackText={isModal ? "2" : "DS"}
                className={
                  isModal
                    ? "size-12 md:size-14 border-2 border-slate-300 dark:border-slate-600 shadow-lg"
                    : "size-12 md:size-16 border-2 border-slate-350 dark:border-slate-500 shadow-md group-hover/pod-item:shadow-slate-400/20"
                }
                fallbackClassName={
                  isModal
                    ? "bg-slate-100 dark:bg-slate-800 font-black text-slate-700 dark:text-slate-300 text-sm"
                    : "bg-slate-250 dark:bg-slate-855 text-xs font-black text-slate-500"
                }
              />
            </div>

            <span
              className={
                isModal
                  ? "font-bold text-xs text-dark-blue dark:text-white truncate max-w-full"
                  : "text-[10px] md:text-xs font-black truncate max-w-full text-dark-blue dark:text-zinc-200 px-1"
              }
            >
              {getWarriorDisplayName(top3[1])}
            </span>
            <span
              className={
                isModal
                  ? "text-[11px] font-black text-primary"
                  : "text-[9px] md:text-[10px] text-slate-500 dark:text-slate-400 font-extrabold mb-2"
              }
            >
              {top3[1].final_score.toFixed(0)} PTS
            </span>

            {isModal && (
              <div className="w-full h-16 md:h-20 bg-gradient-to-t from-slate-200 to-slate-100 dark:from-slate-800 dark:to-slate-700 rounded-t-2xl mt-2 flex items-center justify-center font-black text-lg text-slate-500 dark:text-slate-400">
                #2
              </div>
            )}
          </motion.div>
        ) : isModal ? (
          <div className="w-full h-16 md:h-20 opacity-20 bg-slate-100 dark:bg-slate-800 rounded-t-2xl" />
        ) : (
          <div className="h-16 w-full" />
        )}

        {!isModal && (
          <div className="w-full h-18 md:h-24 bg-slate-100/30 dark:bg-white/[0.05] bg-gradient-to-t from-slate-400/30 via-slate-400/10 to-transparent dark:from-slate-500/25 dark:via-slate-500/10 dark:to-transparent border-t-2 border-x-0 border-b-0 border-sky-400 dark:border-t-sky-300 rounded-t-2xl flex items-center justify-center relative shadow-[0_0_15px_rgba(148,163,184,0.08)] dark:shadow-[0_0_25px_rgba(148,163,184,0.12)] transition-all duration-300 group-hover/pod-item:border-t-sky-300 dark:group-hover/pod-item:border-t-sky-200 group-hover/pod-item:shadow-[0_0_30px_rgba(148,163,184,0.2)]">
            <span className="text-3xl md:text-5xl font-black text-sky-600 dark:text-sky-300 select-none font-mono tracking-tighter drop-shadow-[0_0_10px_rgba(56,189,248,0.4)]">
              2
            </span>
          </div>
        )}
      </div>

      {/* 1st Place (Center - Gold) */}
      <div
        className={cn(
          "flex flex-col items-center flex-1 max-w-[140px] relative group/pod-item",
          isModal ? "-mt-4" : "z-10"
        )}
      >
        {top3[0] ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ duration: 0.5 }}
            whileHover={isModal ? undefined : { y: -4 }}
            className="flex flex-col items-center text-center w-full relative"
          >
            <div className="relative mb-2 mt-4">
              <motion.div
                animate={
                  isModal ? { y: [0, -5, 0], rotate: [-2, 2, -2] } : { y: [0, -3, 0] }
                }
                transition={{
                  repeat: Infinity,
                  duration: isModal ? 2.5 : 2,
                  ease: "easeInOut",
                }}
                className={cn(
                  "absolute left-1/2 -translate-x-1/2 text-amber-500 z-20",
                  isModal ? "-top-7" : "-top-6"
                )}
              >
                <Crown
                  className={
                    isModal
                      ? "size-7 md:size-8 fill-amber-400 drop-shadow-md"
                      : "size-6 md:size-7 fill-amber-500 drop-shadow"
                  }
                />
              </motion.div>

              {!isModal && (
                <>
                  <motion.div
                    animate={{ opacity: [0.4, 1, 0.4], scale: [0.9, 1.1, 0.9] }}
                    transition={{ repeat: Infinity, duration: 1.5, delay: 0.2 }}
                    className="absolute -top-7 -right-3 text-amber-400"
                  >
                    <Sparkles className="size-3 fill-amber-400" />
                  </motion.div>
                  <motion.div
                    animate={{ opacity: [0.3, 0.9, 0.3], scale: [0.8, 1, 0.8] }}
                    transition={{ repeat: Infinity, duration: 1.8, delay: 0.5 }}
                    className="absolute -top-6 -left-5 text-amber-400"
                  >
                    <Sparkles className="size-2.5 fill-amber-500" />
                  </motion.div>
                </>
              )}

              <LeaderboardAvatar
                src={top3[0].avatar_url}
                alt={getWarriorDisplayName(top3[0])}
                fallbackText={isModal ? "1" : "DS"}
                className={
                  isModal
                    ? "size-16 md:size-20 border-4 border-amber-400 shadow-2xl ring-4 ring-amber-400/20"
                    : "size-16 md:size-20 border-4 border-amber-400 dark:border-amber-500 shadow-lg group-hover/pod-item:shadow-amber-500/25"
                }
                fallbackClassName={
                  isModal
                    ? "bg-amber-50 dark:bg-amber-950/40 font-black text-amber-600 dark:text-amber-400 text-lg"
                    : "bg-amber-500/10 dark:bg-amber-950/20 text-sm font-black text-amber-600 dark:text-amber-400"
                }
              />
            </div>

            <span className="text-xs md:text-sm font-black truncate max-w-full text-dark-blue dark:text-white px-1">
              {getWarriorDisplayName(top3[0])}
            </span>
            <span
              className={
                isModal
                  ? "text-xs font-black text-primary"
                  : "text-[10px] md:text-xs text-amber-650 dark:text-amber-400 font-extrabold mb-2"
              }
            >
              {top3[0].final_score.toFixed(0)} PTS
            </span>

            {isModal && (
              <div className="w-full h-24 md:h-28 bg-gradient-to-t from-amber-300 to-amber-200 dark:from-amber-600/40 dark:to-amber-500/40 rounded-t-2xl mt-2 flex items-center justify-center font-black text-2xl text-amber-700 dark:text-amber-300 shadow-inner">
                #1
              </div>
            )}
          </motion.div>
        ) : !isModal ? (
          <div className="h-16 w-full" />
        ) : null}

        {!isModal && (
          <div className="w-full h-24 md:h-32 bg-slate-100/30 dark:bg-white/[0.05] bg-gradient-to-t from-amber-500/30 via-amber-500/15 to-transparent dark:from-amber-500/25 dark:via-amber-500/10 dark:to-transparent border-t-4 border-x-0 border-b-0 border-amber-400 dark:border-t-amber-400 rounded-t-2xl flex items-center justify-center relative shadow-[0_0_15px_rgba(245,158,11,0.1)] dark:shadow-[0_0_25px_rgba(245,158,11,0.15)] transition-all duration-300 group-hover/pod-item:border-t-amber-300 dark:group-hover/pod-item:border-t-amber-300 group-hover/pod-item:shadow-[0_0_30px_rgba(245,158,11,0.25)]">
            <span className="text-4xl md:text-6xl font-black text-amber-600 dark:text-amber-300 select-none font-mono tracking-tighter drop-shadow-[0_0_10px_rgba(245,158,11,0.4)]">
              1
            </span>
          </div>
        )}
      </div>

      {/* 3rd Place (Right - Bronze) */}
      <div className="flex flex-col items-center flex-1 max-w-[120px] relative group/pod-item">
        {top3[2] ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.2 }}
            whileHover={isModal ? undefined : { y: -4 }}
            className="flex flex-col items-center text-center w-full"
          >
            <div className="relative mb-2 mt-4">
              <motion.div
                animate={{ y: [0, -3, 0] }}
                transition={{
                  repeat: Infinity,
                  duration: isModal ? 2.2 : 2,
                  ease: "easeInOut",
                }}
                className={cn(
                  "absolute left-1/2 -translate-x-1/2 z-20",
                  isModal
                    ? "-top-6 text-orange-600 dark:text-orange-400"
                    : "-top-5 text-orange-700 dark:text-orange-400"
                )}
              >
                <Medal
                  className={
                    isModal
                      ? "size-5 md:size-6 fill-orange-200 dark:fill-orange-900 drop-shadow"
                      : "size-4 md:size-5 fill-orange-100 dark:fill-orange-900/60 drop-shadow"
                  }
                />
              </motion.div>

              <LeaderboardAvatar
                src={top3[2].avatar_url}
                alt={getWarriorDisplayName(top3[2])}
                fallbackText={isModal ? "3" : "DS"}
                className={
                  isModal
                    ? "size-12 md:size-14 border-2 border-orange-300 dark:border-orange-700 shadow-lg"
                    : "size-10 md:size-14 border-2 border-orange-400/60 dark:border-orange-500 shadow-md group-hover/pod-item:shadow-orange-500/20"
                }
                fallbackClassName={
                  isModal
                    ? "bg-orange-50 dark:bg-orange-950/30 font-black text-orange-700 dark:text-orange-400 text-sm"
                    : "bg-orange-500/10 dark:bg-orange-950/20 text-xs font-black text-orange-600 dark:text-orange-500"
                }
              />
            </div>

            <span
              className={
                isModal
                  ? "font-bold text-xs text-dark-blue dark:text-white truncate max-w-full"
                  : "text-[10px] md:text-xs font-black truncate max-w-full text-dark-blue dark:text-zinc-300 px-1"
              }
            >
              {getWarriorDisplayName(top3[2])}
            </span>
            <span
              className={
                isModal
                  ? "text-[11px] font-black text-primary"
                  : "text-[9px] md:text-[10px] text-orange-500 dark:text-orange-400 font-extrabold mb-2"
              }
            >
              {top3[2].final_score.toFixed(0)} PTS
            </span>

            {isModal && (
              <div className="w-full h-12 md:h-14 bg-gradient-to-t from-orange-200 to-orange-100 dark:from-orange-900/40 dark:to-orange-800/40 rounded-t-2xl mt-2 flex items-center justify-center font-black text-lg text-orange-700 dark:text-orange-400">
                #3
              </div>
            )}
          </motion.div>
        ) : isModal ? (
          <div className="w-full h-12 md:h-14 opacity-20 bg-orange-100 dark:bg-orange-950/20 rounded-t-2xl" />
        ) : (
          <div className="h-16 w-full" />
        )}

        {!isModal && (
          <div className="w-full h-12 md:h-16 bg-slate-100/30 dark:bg-white/[0.05] bg-gradient-to-t from-orange-500/30 via-orange-500/15 to-transparent dark:from-orange-550/25 dark:via-orange-550/10 dark:to-transparent border-t-2 border-x-0 border-b-0 border-orange-400 dark:border-t-orange-400 rounded-t-2xl flex items-center justify-center relative shadow-[0_0_15px_rgba(249,115,22,0.08)] dark:shadow-[0_0_25px_rgba(249,115,22,0.12)] transition-all duration-300 group-hover/pod-item:border-t-orange-300 dark:group-hover/pod-item:border-t-orange-300 group-hover/pod-item:shadow-[0_0_30px_rgba(249,115,22,0.2)]">
            <span className="text-2xl md:text-4xl font-black text-orange-600 dark:text-orange-300 select-none font-mono tracking-tighter drop-shadow-[0_0_10px_rgba(249,115,22,0.4)]">
              3
            </span>
          </div>
        )}
      </div>
    </div>
  );
}

const RETRO_RANK_COLORS = [
  "bg-amber-400 border-zinc-900 text-zinc-900 font-black",
  "bg-zinc-300 border-zinc-900 text-zinc-900 font-black",
  "bg-amber-600 border-zinc-900 text-white font-black",
];

export function GameLeaderboardRetroTable({
  leaderboard,
}: {
  leaderboard: GameLeaderboardRow[];
}) {
  return (
    <div className="w-full bg-white dark:bg-navy-blue border-3 border-zinc-900 dark:border-zinc-700 p-4 font-mono text-zinc-900 dark:text-zinc-100 shadow-md">
      <div className="flex items-center gap-2 border-b-2 border-zinc-900 dark:border-zinc-700 pb-2 mb-3">
        <Trophy className="w-5 h-5 text-amber-500" />
        <span className="text-sm font-extrabold tracking-wider">
          BẢNG VÀNG DŨNG SĨ
        </span>
      </div>

      {leaderboard.length === 0 ? (
        <div className="text-center py-8 text-xs text-zinc-450 dark:text-zinc-500 font-bold">
          Chưa có dũng sĩ nào ghi danh trên bảng vàng.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-zinc-200 dark:border-zinc-800 text-zinc-550 dark:text-zinc-400 font-extrabold">
                <th className="py-2 pr-2 text-center w-10">Hạng</th>
                <th className="py-2">Dũng Sĩ</th>
                <th className="py-2 text-right">Điểm Số</th>
                <th className="py-2 text-right">Vàng</th>
                <th className="py-2 text-right hidden sm:table-cell">Thời Gian</th>
                <th className="py-2 text-right hidden sm:table-cell">Lượt Chơi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800/50">
              {leaderboard.map((row, idx) => {
                const isTop3 = idx < 3;
                return (
                  <tr
                    key={row.user_id}
                    className="hover:bg-zinc-50 dark:hover:bg-zinc-800/40 transition-colors font-bold"
                  >
                    <td className="py-2 pr-2 text-center">
                      {isTop3 ? (
                        <span
                          className={`inline-flex items-center justify-center w-6 h-6 border border-2 text-[10px] ${RETRO_RANK_COLORS[idx]}`}
                        >
                          {idx + 1}
                        </span>
                      ) : (
                        <span className="text-zinc-500 dark:text-zinc-400">
                          {idx + 1}
                        </span>
                      )}
                    </td>
                    <td className="py-2">
                      <div className="flex items-center gap-2">
                        <LeaderboardAvatar
                          src={row.avatar_url}
                          alt={getWarriorDisplayName(row)}
                          className="size-5 rounded-none border border-zinc-900 dark:border-zinc-700"
                          imageClassName="rounded-none"
                          fallbackClassName="rounded-none bg-zinc-200 dark:bg-zinc-800 text-[9px] text-zinc-550 font-bold"
                        />
                        <span className="truncate max-w-[120px] sm:max-w-none text-zinc-900 dark:text-zinc-200">
                          {getWarriorDisplayName(row)}
                        </span>
                      </div>
                    </td>
                    <td className="py-2 text-right text-cyan-600 dark:text-cyan-400">
                      {row.final_score.toFixed(0)} PTS
                    </td>
                    <td className="py-2 text-right text-amber-500 font-black">
                      🪙{row.gold}
                    </td>
                    <td className="py-2 text-right hidden sm:table-cell text-zinc-500 dark:text-zinc-400">
                      {row.total_time_response.toFixed(1)}s
                    </td>
                    <td className="py-2 text-right hidden sm:table-cell text-zinc-500 dark:text-zinc-400">
                      {row.attempt_count}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
