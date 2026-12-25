import React from "react";
import type { PoolType } from "../types";

interface PoolTypeSelectorProps {
  value: PoolType;
  onChange: (value: PoolType) => void;
  label?: string;
  disabled?: boolean;
}

export function PoolTypeSelector({
  value,
  onChange,
  label = "Phân loại câu hỏi",
  disabled,
}: PoolTypeSelectorProps) {
  const options = [
    { id: "PRACTICE", label: "Luyện tập", icon: "🏋️" },
    { id: "EXAM", label: "Kiểm tra", icon: "📝" },
    { id: "GAME", label: "Trò chơi", icon: "🎮" },
  ] as const;

  return (
    <fieldset disabled={disabled} className="min-w-0 space-y-3">
      <legend className="text-sm font-semibold text-slate-700 dark:text-slate-200">
        {label}
      </legend>
      <div className="grid grid-cols-3 gap-1 sm:flex sm:flex-wrap sm:gap-3">
        {options.map((opt) => {
          const isActive = value === opt.id;
          return (
            <button
              key={opt.id}
              type="button"
              aria-pressed={isActive}
              onClick={() => onChange(opt.id)}
              className={`px-1 sm:px-5 py-2.5 rounded-2xl text-xs sm:text-sm font-bold border-2 transition-colors flex items-center justify-center gap-2 disabled:cursor-default ${isActive
                  ? "border-primary bg-primary/10 text-primary dark:bg-primary/20"
                  : "border-gray-100 dark:border-white/10 bg-transparent text-gray-navy dark:text-light-blue opacity-55 hover:opacity-100"
                }`}
            >
              <span aria-hidden="true" className="hidden sm:inline">{opt.icon}</span>
              <span>{opt.label}</span>
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
