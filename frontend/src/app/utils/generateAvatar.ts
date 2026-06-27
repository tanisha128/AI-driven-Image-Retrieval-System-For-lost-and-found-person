export function generateAvatar(name: string, type: 'missing' | 'found'): string {
  // Create a canvas element
  const canvas = document.createElement('canvas');
  canvas.width = 200;
  canvas.height = 200;
  const ctx = canvas.getContext('2d');

  if (!ctx) return '';

  // Generate a consistent color based on the name
  const getColor = (str: string) => {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
      hash = str.charCodeAt(i) + ((hash << 5) - hash);
    }

    const hue = hash % 360;
    return `hsl(${hue}, 65%, ${type === 'missing' ? '55%' : '60%'})`;
  };

  // Background gradient
  const gradient = ctx.createLinearGradient(0, 0, 200, 200);
  const baseColor = getColor(name);
  gradient.addColorStop(0, baseColor);
  gradient.addColorStop(1, adjustBrightness(baseColor, -10));

  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 200, 200);

  // Add initials
  const initials = name
    .split(' ')
    .map(word => word[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);

  ctx.fillStyle = '#FFFFFF';
  ctx.font = 'bold 80px Inter, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(initials, 100, 100);

  // Add a subtle pattern
  ctx.globalAlpha = 0.1;
  for (let i = 0; i < 20; i++) {
    const x = Math.random() * 200;
    const y = Math.random() * 200;
    const size = Math.random() * 30 + 10;
    ctx.fillStyle = '#FFFFFF';
    ctx.beginPath();
    ctx.arc(x, y, size, 0, Math.PI * 2);
    ctx.fill();
  }

  return canvas.toDataURL();
}

function adjustBrightness(hslColor: string, percent: number): string {
  const match = hslColor.match(/hsl\((\d+),\s*(\d+)%,\s*(\d+)%\)/);
  if (!match) return hslColor;

  const h = match[1];
  const s = match[2];
  const l = Math.max(0, Math.min(100, parseInt(match[3]) + percent));

  return `hsl(${h}, ${s}%, ${l}%)`;
}
