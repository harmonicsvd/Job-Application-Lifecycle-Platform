interface WordmarkProps {
  className?: string;
  color?: "white" | "forest";
}

export default function Wordmark({ className = "", color = "white" }: WordmarkProps) {
  const textColor = color === "forest" ? "text-[#17231F]" : "text-white";
  const periodColor = color === "forest" ? "text-[#A8C7A7]" : "text-sage";
  return (
    <span className={`font-extrabold font-display lowercase tracking-tight ${textColor} ${className}`}>
      sniff<span className={periodColor}>.</span>
    </span>
  );
}
