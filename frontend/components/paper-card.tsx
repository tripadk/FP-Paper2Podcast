export type PaperShelfItem = {
  id: string;
  title: string;
  description: string;
  paperId?: string;
  href?: string;
};

type Props = {
  paper: PaperShelfItem;
  onView?: (paperId: string) => void;
};

export function PaperCard({ paper, onView }: Props) {
  const description = (paper.description || "No summary available yet.").slice(0, 110);
  const handleSelect = () => {
    if (paper.paperId && onView) {
      onView(paper.paperId);
      return;
    }
    if (paper.href) {
      window.open(paper.href, "_blank", "noopener,noreferrer");
    }
  };

  return (
    <article
      className="min-w-[260px] h-[160px] cursor-pointer snap-start rounded-xl bg-gradient-to-br from-blue-600 to-purple-600 p-4 shadow-lg transition-all duration-300 hover:scale-105"
      onClick={handleSelect}
    >
      <div className="mb-2 h-24 rounded-lg bg-black/30" />
      <h3 className="line-clamp-1 text-white font-semibold">{paper.title}</h3>
      <p className="mt-1 line-clamp-2 text-sm text-gray-200">{description}</p>
    </article>
  );
}
