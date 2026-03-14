import { PaperCard, type PaperShelfItem } from "@/components/paper-card";

type Props = {
  papers: PaperShelfItem[];
  onView?: (paperId: string) => void;
};

export function PaperRow({ papers, onView }: Props) {
  return (
    <div className="scrollbar-hide flex gap-6 overflow-x-auto scroll-smooth pb-4">
      {papers.map((paper) => (
        <PaperCard key={paper.id} paper={paper} onView={onView} />
      ))}
    </div>
  );
}
