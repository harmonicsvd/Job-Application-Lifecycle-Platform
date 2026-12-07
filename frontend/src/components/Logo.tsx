interface LogoProps {
  className?: string;
}

export default function Logo({ className = "" }: LogoProps) {
  return (
    <span className={`font-extrabold font-display text-white tracking-tight ${className}`}>
      sniff<span className="text-sage">.</span>
    </span>
  );
}
