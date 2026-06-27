interface ScoreBarProps {
  label: string;
  score: number;
  showPercentage?: boolean;
}

export default function ScoreBar({ label, score, showPercentage = true }: ScoreBarProps) {
  const getColor = () => {
    if (score >= 0.85) return '#10B981';
    if (score >= 0.65) return '#F97316';
    return '#EF4444';
  };

  return (
    <div>
      <div className="flex justify-between mb-2">
        <span className="text-sm text-[#9CA3AF]">{label}</span>
        {showPercentage && (
          <span className="text-sm font-semibold text-white">
            {Math.round(score * 100)}%
          </span>
        )}
      </div>
      <div className="w-full bg-[#2A3A5C] h-2 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{
            width: `${score * 100}%`,
            backgroundColor: getColor(),
          }}
        />
      </div>
    </div>
  );
}
