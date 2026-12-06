export default function Logo({ className = "" }) {
  return (
    <span className={`font-extrabold font-display text-white tracking-tight ${className}`}>
      sniff<span className="text-sage">.</span>
    </span>
  );
}