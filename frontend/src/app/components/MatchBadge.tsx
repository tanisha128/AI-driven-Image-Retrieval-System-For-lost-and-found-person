interface MatchBadgeProps {
  score: number;
  size?: 'sm' | 'md' | 'lg';
}

export default function MatchBadge({ score, size = 'md' }: MatchBadgeProps) {
  const getMatchType = () => {
    if (score >= 0.85) return { label: 'STRONG MATCH', color: 'bg-[#10B981] text-white' };
    if (score >= 0.65) return { label: 'POSSIBLE MATCH', color: 'bg-[#F97316] text-white' };
    return { label: 'NO MATCH', color: 'bg-[#EF4444] text-white' };
  };

  const sizeClasses = {
    sm: 'px-3 py-1 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-6 py-3 text-base',
  };

  const match = getMatchType();

  return (
    <span className={`inline-block rounded-full font-semibold ${match.color} ${sizeClasses[size]}`}>
      {match.label}
    </span>
  );
}
