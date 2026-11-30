"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import * as Popover from "@radix-ui/react-popover";
import { Check, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";
import { getLessonNavigationGroups } from "../lib/lesson-navigation";

interface LessonTabsBarProps {
  slug: string;
  isPreview?: boolean;
}

export function LessonTabsBar({ slug, isPreview = false }: LessonTabsBarProps) {
  const pathname = usePathname();
  const [openGroup, setOpenGroup] = useState<string | null>(null);
  const groups = getLessonNavigationGroups(slug, isPreview);
  const activeGroup = groups.find((group) => group.items.some((item) => item.isActive(pathname)));
  const activeItem = activeGroup?.items.find((item) => item.isActive(pathname));

  return (
    <nav aria-label="Nội dung bài học" className="sticky top-0 z-30 border-b border-border bg-background/95 backdrop-blur-xl">
      <div className="flex items-center justify-between gap-3">
        <div className="flex gap-2 sm:gap-6">
          {groups.map((group) => {
            const Icon = group.icon;
            const isActive = activeGroup?.id === group.id;
            return (
              <Popover.Root key={group.id} open={openGroup === group.id} onOpenChange={(open) => setOpenGroup(open ? group.id : null)}>
                <Popover.Trigger asChild>
                  <button type="button" className={cn(
                    "relative flex items-center gap-2 border-b-[3px] px-3 py-4 text-sm font-bold transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary sm:px-5 sm:text-base",
                    isActive ? "border-primary text-primary" : "border-transparent text-muted-foreground hover:text-primary",
                  )}>
                    <Icon className="size-4" aria-hidden="true" />
                    {group.label}
                    <ChevronDown aria-hidden="true" className={cn("size-4 transition-transform", openGroup === group.id && "rotate-180")} />
                  </button>
                </Popover.Trigger>
                <Popover.Portal>
                  <Popover.Content align="start" sideOffset={8} aria-label={group.label} className="z-50 w-64 rounded-2xl border border-border bg-popover p-2 text-popover-foreground shadow-xl shadow-black/10 focus:outline-none">
                    <p className="px-3 pb-2 pt-1 text-xs font-bold uppercase tracking-widest text-muted-foreground">{group.label}</p>
                    {group.items.map((item) => {
                      const ItemIcon = item.icon;
                      const selected = item.isActive(pathname);
                      return (
                        <Popover.Close asChild key={item.id}>
                          <Link href={item.href} aria-current={selected ? "page" : undefined} onClick={() => {
                            setOpenGroup(null);
                            document.querySelector("main")?.scrollTo({ top: 0, behavior: "smooth" });
                          }} className={cn(
                            "flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary",
                            selected ? "bg-primary/10 font-bold text-primary" : "hover:bg-muted",
                          )}>
                            <ItemIcon className="size-4" aria-hidden="true" />
                            {item.label}
                            {selected && <Check className="ml-auto size-4" aria-hidden="true" />}
                          </Link>
                        </Popover.Close>
                      );
                    })}
                  </Popover.Content>
                </Popover.Portal>
              </Popover.Root>
            );
          })}
        </div>
        {activeItem && <span className="hidden text-sm text-muted-foreground sm:block">Đang xem: <span className="font-semibold text-foreground">{activeItem.label}</span></span>}
      </div>
    </nav>
  );
}
