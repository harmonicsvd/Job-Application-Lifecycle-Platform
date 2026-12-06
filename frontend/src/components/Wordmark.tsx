interface WordmarkProps {
  className?: string;
  color?: "white" | "forest";
}

export default function Wordmark({ className = "", color = "white" }: WordmarkProps) {
  const textColor = color === "forest" ? "text-[#17231F]" : "text-white";
  return (
    <span className={`font-extrabold font-display lowercase tracking-tight ${textColor} ${className}`}>
      sniff<span className="text-sage">.</span>
    </span>
  );
}
