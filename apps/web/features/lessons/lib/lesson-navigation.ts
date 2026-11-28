import { BookOpen, Code2, Dumbbell, Gamepad2, ListRestart, MessageSquareQuote, Swords, Video } from "lucide-react";

export function getLessonNavigationGroups(slug: string, isPreview = false) {
  const base = `/lessons/${slug}`;
  const suffix = isPreview ? "?preview=true" : "";
  const item = (id: string, label: string, icon: typeof BookOpen, segment = id) => {
    const path = segment ? `${base}/${segment}` : base;
    return {
      id, label, icon, href: `${path}${suffix}`,
      isActive: (pathname: string) => segment
        ? pathname === path || pathname.startsWith(`${path}/`)
        : pathname === base || pathname === `${base}/` || pathname === `${base}/theory`,
    };
  };

  return [
    { id: "theory", label: "Lý thuyết", icon: BookOpen, items: [
      item("theory", "Lý thuyết", BookOpen, ""),
      item("video", "Video", Video),
    ] },
    { id: "exercises", label: "Bài tập", icon: Dumbbell, items: [
      item("essay", "Bài tập tự luận", MessageSquareQuote),
      item("practice", "Luyện tập", ListRestart),
      item("homework", "Bài tập coding", Code2),
      item("arena", "Luyện tập thi đấu", Swords),
      item("fun", "Game vui", Gamepad2),
    ] },
  ];
}
