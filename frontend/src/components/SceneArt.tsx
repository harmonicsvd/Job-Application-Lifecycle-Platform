interface SceneArtProps {
  viewBox: string;
}

const INK = "#17231F";
const LEAF = "#226B54";
const SAGE = "#A8C7A7";
const PAPER = "#F5F5F0";
const LINE = { stroke: INK, strokeWidth: 3.5, strokeLinecap: "round", strokeLinejoin: "round", fill: "none" };

export function SceneArt({ viewBox }: SceneArtProps) {
  return (
    <svg
      viewBox={viewBox}
      preserveAspectRatio="xMidYMid meet"
      className="h-full w-full"
      role="img"
      aria-label="A desk setup with a laptop where a job application is submitted, an email arrives, and SNIFF organizes it into a dashboard."
    >
      <defs>
        <filter id="sketch" x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="3" result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale="3.2" xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </defs>

      <g className="scene-world" filter="url(#sketch)">
        {/* soft backdrop blob + floor */}
        <path className="scene-blob" d="M520 250 C600 120 900 110 1120 160 C1340 210 1400 420 1330 600 C1260 760 900 800 700 760 C480 720 420 380 520 250Z" fill={SAGE} opacity="0.28" />
        <path d="M380 762 C700 756 1100 766 1420 760" {...LINE} strokeWidth={3} />
        <path d="M470 778 C620 775 700 780 820 777" {...LINE} strokeWidth={2} opacity={0.5} />

        {/* desk */}
        <path d="M540 556 C700 553 900 558 1102 555" {...LINE} strokeWidth={4} />
        <path d="M546 570 C720 568 900 572 1096 569" {...LINE} strokeWidth={2.5} />
        <path d="M572 572 L566 760 M1074 572 L1082 760" {...LINE} />

        {/* plant */}
        <g className="scene-plant">
          <path d="M580 556 L574 506 L626 506 L620 556" {...LINE} fill={PAPER} />
          <path d="M600 506 C596 470 572 455 556 450 C566 472 580 490 600 506 M600 506 C606 462 628 440 650 438 C642 466 624 488 600 506 M600 506 C600 470 604 446 610 428" {...LINE} fill={SAGE} strokeWidth={3} />
        </g>

        {/* mug */}
        <path d="M1010 556 L1006 520 L1044 520 L1040 556 M1044 530 C1058 530 1058 548 1042 548" {...LINE} fill={PAPER} />

        {/* laptop */}
        <g className="scene-laptop">
          <path d="M640 540 L652 316 C652 312 655 309 660 309 L944 309 C949 309 952 312 952 316 L962 540Z" {...LINE} fill={PAPER} />
          <path d="M610 540 L992 540 C996 548 990 556 984 556 L618 556 C612 556 606 548 610 540Z" {...LINE} fill={SAGE} />
        </g>
      </g>

      {/* screen contents (not displaced so text stays crisp) */}
      <g className="scene-screen-job">
        <rect x="668" y="326" width="268" height="200" rx="6" fill="#FFFFFF" stroke="#DDE2DA" strokeWidth="1.5" />
        <circle cx="682" cy="338" r="3" fill={SAGE} /><circle cx="692" cy="338" r="3" fill={SAGE} /><circle cx="702" cy="338" r="3" fill={SAGE} />
        <text x="684" y="372" className="svg-heading" fontSize="17" fill={INK}>Product Engineer</text>
        <text x="684" y="392" className="svg-ui" fontSize="11" fill="#5A6B64">Northstar Studio · Remote</text>
        <rect x="684" y="408" width="200" height="6" rx="3" fill="#DDE2DA" />
        <rect x="684" y="422" width="168" height="6" rx="3" fill="#DDE2DA" />
        <rect x="684" y="436" width="184" height="6" rx="3" fill="#DDE2DA" />
        <g className="scene-apply">
          <rect x="826" y="478" width="94" height="32" rx="16" fill={LEAF} />
          <text x="873" y="499" textAnchor="middle" className="svg-ui" fontSize="12" fontWeight="600" fill="#FFFFFF">Apply</text>
        </g>
        <g className="scene-submitted" opacity="0">
          <rect x="684" y="478" width="236" height="32" rx="16" fill={SAGE} />
          <text x="802" y="499" textAnchor="middle" className="svg-ui" fontSize="12" fontWeight="600" fill={INK}>✓ Application submitted</text>
        </g>
        <path className="scene-cursor" d="M0 0 L0 18 L5 13 L9 21 L12 20 L8 12 L15 12Z" fill={INK} stroke="#FFFFFF" strokeWidth="1.2" transform="translate(720 400)" />
      </g>

      <g className="scene-screen-dash" opacity="0">
        <rect x="668" y="326" width="268" height="200" rx="6" fill="#FFFFFF" stroke="#DDE2DA" strokeWidth="1.5" />
        <text x="682" y="350" className="svg-mark" fontSize="15" fill={INK}>sniff<tspan fill={SAGE}>.</tspan></text>
        <text x="922" y="350" textAnchor="end" className="svg-ui" fontSize="9" fill="#5A6B64">Synced just now</text>
        {[
          ["Company", 682],
          ["Role", 778],
          ["Status", 868],
        ].map(([t, x]) => (
          <text key={t} x={x} y="374" className="svg-ui" fontSize="8.5" fontWeight="600" fill="#5A6B64">{String(t).toUpperCase()}</text>
        ))}
        <line x1="682" y1="381" x2="922" y2="381" stroke="#DDE2DA" />
        <DashRow y={402} c="Lumen Labs" r="Designer" s="Interview" />
        <DashRow y={428} c="Fieldwork" r="Frontend Dev" s="Applied" />
        <g className="scene-newrow" opacity="0">
          <rect x="676" y="446" width="252" height="28" rx="5" fill={SAGE} opacity="0.35" />
          <DashRow y={465} c="Northstar Studio" r="Product Eng." s="Applied" bold />
        </g>
        <g className="scene-success" opacity="0">
          <circle cx="905" cy="500" r="11" fill={LEAF} />
          <path d="M899 500 L903 504 L911 496" stroke="#FFFFFF" strokeWidth="2.4" fill="none" strokeLinecap="round" />
          <text x="888" y="504" textAnchor="end" className="svg-ui" fontSize="10" fill={LEAF} fontWeight="600">1 new application</text>
        </g>
      </g>

      {/* email notification */}
      <g className="scene-email" opacity="0">
        <rect x="800" y="120" width="360" height="140" rx="16" fill="#FFFFFF" stroke={INK} strokeWidth="2.5" filter="url(#sketch)" />
        <path d="M820 150 L850 150 L850 172 L820 172Z M820 150 L835 163 L850 150" fill="none" stroke={LEAF} strokeWidth="2" strokeLinejoin="round" />
        <text x="865" y="165" className="svg-heading" fontSize="16" fill={INK}>Application received</text>
        <text x="865" y="183" className="svg-ui" fontSize="11" fill="#5A6B64">careers@northstar.studio · now</text>
        <rect className="scene-hl-1" x="825" y="200" width="105" height="22" rx="4" fill={SAGE} opacity="0.7" />
        <rect className="scene-hl-2" x="945" y="200" width="120" height="22" rx="4" fill={SAGE} opacity="0.7" />
        <text x="825" y="216" className="svg-ui" fontSize="13" fill={INK}>Northstar Studio — Product Engineer</text>
        <text x="825" y="245" className="svg-ui" fontSize="12" fill="#5A6B64">We've received your application.</text>
        <rect className="scene-hl-3" x="1025" y="230" width="62" height="20" rx="4" fill={SAGE} opacity="0.7" />
        <text x="1029" y="245" className="svg-ui" fontSize="12" fill={INK} fontWeight="600">Applied</text>
      </g>

      {/* discovery trail + extracted chips */}
      <path className="scene-trail" d="M1170 210 C1230 210 1210 300 1270 320" fill="none" stroke={LEAF} strokeWidth="3" strokeLinecap="round" strokeDasharray="2 9" />
      <circle className="scene-nose" cx="1170" cy="210" r="7" fill={LEAF} opacity="0" />
      <Chip cls="scene-chip-1" y={330} label="Company" value="Northstar Studio" />
      <Chip cls="scene-chip-2" y={396} label="Role" value="Product Engineer" />
      <Chip cls="scene-chip-3" y={462} label="Status" value="Applied" />
    </svg>
  );
}

interface DashRowProps {
  y: number;
  c: string;
  r: string;
  s: string;
  bold?: boolean;
}

function DashRow({ y, c, r, s, bold }: DashRowProps) {
  const w = bold ? 600 : 400;
  return (
    <g className="svg-ui" fontSize="10" fill={INK} fontWeight={w}>
      <text x="682" y={y}>{c}</text>
      <text x={778} y={y}>{r}</text>
      <rect x="864" y={y - 11} width="54" height="15" rx={7.5} fill={s === "Interview" ? "#DDE2DA" : SAGE} />
      <text x={891} y={y} textAnchor="middle" fontSize="9">{s}</text>
    </g>
  );
}

interface ChipProps {
  cls: string;
  y: number;
  label: string;
  value: string;
}

function Chip({ cls, y, label, value }: ChipProps) {
  return (
    <g className={cls} opacity="0">
      <rect x="1270" y={y} width="200" height="52" rx="12" fill="#FFFFFF" stroke={LEAF} strokeWidth="2" />
      <text x={1286} y={y + 20} className="svg-ui" fontSize="9.5" fontWeight="600" fill="#5A6B64">{label.toUpperCase()}</text>
      <text x={1286} y={y + 40} className="svg-heading" fontSize="15" fill={INK}>{value}</text>
    </g>
  );
}
