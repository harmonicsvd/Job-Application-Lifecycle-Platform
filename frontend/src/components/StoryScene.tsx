import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { SceneArt } from "./SceneArt";
import AuthPanel from "./AuthPanel";
import LoginModal from "./LoginModal";
import Wordmark from "./Wordmark";

const DESKTOP_VIEWBOX = "0 0 1600 900";
const MOBILE_VIEWBOX = "260 120 1020 660";

const CAPTIONS = [
  "Submit your application.",
  "The confirmation lands in Gmail.",
  "SNIFF reads it and picks out what matters.",
  "On your next sync, it's on your dashboard.",
];

const API_BASE_URL = (import.meta as any).env.VITE_API_BASE_URL || 'http://localhost:8000';

const handleDirectLogin = () => {
  window.location.href = `${API_BASE_URL}/api/auth/google`;
};

/** Builds the single master timeline. Positions are in "story seconds". */
function buildTimeline(tl: gsap.core.Timeline, includeOutro: boolean) {
  const trail = document.querySelector<SVGPathElement>(".scene-trail");
  const len = trail?.getTotalLength() ?? 300;
  gsap.set(".scene-trail", { strokeDasharray: `${len}`, strokeDashoffset: len, opacity: 0 });
  gsap.set([".scene-hl-1", ".scene-hl-2", ".scene-hl-3"], { scaleX: 0, transformOrigin: "left center" });
  gsap.set(".cap", { autoAlpha: 0, y: 12 });
  gsap.set(".cap-0", { autoAlpha: 1, y: 0 });
  gsap.set(".auth-panel-wrapper", { autoAlpha: 0 });

  // Moment 1 (0-20%) — Desk setup visible, cursor to Apply, submit
  tl.to(".scene-cursor", { x: 860, y: 488, duration: 1.4, ease: "power2.inOut" }, 0.2)
    .to(".scene-apply", { scale: 0.92, transformOrigin: "center", duration: 0.12, yoyo: true, repeat: 1 }, 1.6)
    .to(".scene-apply", { autoAlpha: 0, duration: 0.2 }, 1.85)
    .to(".scene-submitted", { opacity: 1, duration: 0.3 }, 1.9)
    .to(".scene-cursor", { autoAlpha: 0, duration: 0.2 }, 2.1)
    .to(".cap-0", { autoAlpha: 0, y: -12, duration: 0.3 }, 2.4)
    .to(".cap-1", { autoAlpha: 1, y: 0, duration: 0.3 }, 2.6)

  // Moment 2 (20-30%) — Application submitted state holds
  // (Nothing to animate - submitted state visible)

  // Moment 3 (30-45%) — Email notification appears and holds
  tl.fromTo(".scene-email", { opacity: 0, y: 30, scale: 0.9, transformOrigin: "50% 100%" }, { opacity: 1, y: 0, scale: 1.0, duration: 0.6, ease: "back.out(1.6)" }, 2.6)
    .to(".cap-1", { autoAlpha: 0, y: -12, duration: 0.3 }, 4.0)
    .to(".cap-2", { autoAlpha: 1, y: 0, duration: 0.3 }, 4.2)

  // Moment 4 (45-65%) — SNIFF detection (step-by-step, slower)
  tl.to(".scene-nose", { opacity: 1, duration: 0.2 }, 4.2)
    .to(".scene-trail", { opacity: 1, duration: 0.1 }, 4.25)
    .to(".scene-trail", { strokeDashoffset: 0, duration: 1.5, ease: "none" }, 4.3)
    .to(".scene-nose", { x: 100, y: 110, duration: 1.5, ease: "sine.inOut" }, 4.3)
    .to(".scene-nose", { opacity: 0, duration: 0.2 }, 5.7);
  [1, 2, 3].forEach((i) => {
    const at = 5.4 + (i - 1) * 0.7;
    tl.to(`.scene-hl-${i}`, { scaleX: 1, duration: 0.6, ease: "power2.out" }, at).fromTo(
      `.scene-chip-${i}`,
      { opacity: 0, x: 40, scale: 0.9, transformOrigin: "left center" },
      { opacity: 1, x: 0, scale: 1, duration: 0.6, ease: "back.out(1.8)" },
      at + 0.2,
    );
  });

  // Moment 5 (65-80%) — Gentle focus zoom toward laptop, dashboard transition
  tl.to(".cap-2", { autoAlpha: 0, y: -12, duration: 0.3 }, 6.8)
    .to(".cap-3", { autoAlpha: 1, y: 0, duration: 0.3 }, 7.0)
    .to(".cap-3", { autoAlpha: 0, y: -12, duration: 0.3 }, 7.2)
    .to(".scene-stage", {
      scale: 1.1,
      x: "15%",
      y: "-1%",
      duration: 2.0,
      ease: "power2.inOut"
    }, 7.0)
    .to(".scene-email", { autoAlpha: 0, duration: 0.5 }, 7.8)
    .to(".scene-trail", { autoAlpha: 0, duration: 0.5 }, 7.8)
    .to(".scene-screen-job", { opacity: 0, duration: 0.5 }, 8.0)
    .to(".scene-screen-dash", { opacity: 1, duration: 0.5 }, 8.2);

  // Moment 6 (80-88%) — Dashboard update
  const targets: Array<[number, number]> = [[392, 130], [488, 66], [578, 0]];
  targets.forEach(([dx, dy], idx) => {
    tl.to(`.scene-chip-${idx + 1}`, { x: dx, y: dy, scale: 0.42, opacity: 0, duration: 0.8, ease: "power2.in" }, 8.4 + idx * 0.2);
  });
  tl.fromTo(".scene-newrow", { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.6, ease: "power2.out" }, 9.0)
    .fromTo(".scene-success", { opacity: 0, scale: 0.5, transformOrigin: "905px 500px" }, { opacity: 1, scale: 1, duration: 0.6, ease: "back.out(2.5)" }, 9.5)
    .addLabel("organized", 10.0);

  // Moment 7 (88-100%) — Smooth zoom-out, hero-copy scales down and moves to center, auth panel fades in
  tl.to(".hero-copy", { scale: 0.9, y: "-26%", duration: 0.8, ease: "power2.inOut" }, 10.2)
    .to(".auth-panel-wrapper", {scale:1.0, x:"1%",autoAlpha: 1, duration: 0.6, ease: "power2.out" }, 10.8);

  if (includeOutro) {
    tl.to(".cap-3", { autoAlpha: 0, duration: 0.3 }, 10.4)
      .to(".scene-stage", {
        scale: 1.0,
        x: "0%",
        y: "0%",
        duration: 1.2,
        ease: "power2.inOut"
      }, 10.4)
      .to({}, { duration: 0.4 });
  }
}

export default function StoryScene() {
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<ScrollTrigger | null>(null);
  const [reduced, setReduced] = useState(false);
  const [mobile, setMobile] = useState(false);
  const [showLoginModal, setShowLoginModal] = useState(false);
  const auth = useAuth() as any;
  const user = auth?.user;
  const navigate = useNavigate();

  useEffect(() => {
    const rm = window.matchMedia("(prefers-reduced-motion: reduce)");
    const mm = window.matchMedia("(max-width: 767px)");
    const sync = () => { setReduced(rm.matches); setMobile(mm.matches); };
    sync();
    rm.addEventListener("change", sync);
    mm.addEventListener("change", sync);
    return () => { rm.removeEventListener("change", sync); mm.removeEventListener("change", sync); };
  }, []);

  useEffect(() => {
    // Skip story for authenticated users - go directly to dashboard
    if (user) {
      navigate("/");
      return;
    }

    gsap.registerPlugin(ScrollTrigger);
    const ctx = gsap.context(() => {
      if (reduced) {
        const tl = gsap.timeline({ paused: true });
        buildTimeline(tl, false);
        tl.seek("organized");
        return;
      }
      const tl = gsap.timeline({
        defaults: { ease: "power1.inOut" },
        scrollTrigger: {
          trigger: rootRef.current,
          start: "top top",
          end: mobile ? "+=400%" : "+=800%",
          pin: true,
          scrub: 0.8,
        },
      });
      buildTimeline(tl, true);
      triggerRef.current = tl.scrollTrigger ?? null;
    }, rootRef);
    return () => ctx.revert();
  }, [reduced, mobile, user, navigate]);

  const goToAuth = () => {
    // Open login modal for top-right button
    setShowLoginModal(true);
  };

  return (
    <>
      <header className="fixed inset-x-0 top-0 z-30 flex items-center justify-end px-5 py-4 sm:px-10">
        <button
          onClick={goToAuth}
          className="rounded-full border border-[#DDE2DA] bg-white px-5 py-2 text-sm font-medium text-[#17231F] transition-colors hover:border-[#226B54]"
        >
          Log in
        </button>
      </header>

      <section ref={rootRef} className="relative h-svh w-full overflow-hidden bg-[#F5F5F0]">
        <div className="full-page-grain" />
        <div className="scene-stage absolute inset-0 z-10">
          {/* Illustration on right side */}
          <div className="absolute inset-x-0 bottom-0 h-[58%] md:inset-0 md:h-full md:left-[38%] md:w-[62%]">
            <SceneArt viewBox={mobile ? MOBILE_VIEWBOX : DESKTOP_VIEWBOX} />
          </div>

          {/* Left zone: Branding and Auth in single container */}
          <div className="hero-copy absolute left-5 right-5 top-20 md:left-[10%] md:right-auto md:top-[32%] md:max-w-[40%] md:h-fit z-20 flex flex-col items-center md:items-start gap-9">
            <div className="text-center md:text-left">
              <h1 className="sr-only">sniff.</h1>
              <Wordmark className="block text-7xl leading-none sm:text-8xl lg:text-[12rem] mb-2" color="forest" />
              <p className="tagline max-w-full font-heading text-lg font-semibold leading-none text-[#17231F] lg:text-4xl whitespace-nowrap">
                Your job applications, organized.
              </p>
            </div>
            <div className="auth-panel-wrapper opacity-0 w-full">
              <AuthPanel />
            </div>
          </div>

          {!reduced && (
            <div className="pointer-events-none absolute inset-x-5 top-[65%] md:inset-x-auto md:top-[75%] md:left-[55%] z-20">
              {CAPTIONS.map((c, i) => (
                <p key={c} className={`cap cap-${i} absolute w-[min(26rem,85vw)] font-heading text-lg font-semibold text-[#17231F] md:text-xl whitespace-nowrap`}>
                  <span className="mr-2 text-[#226B54]">0{i + 1}</span>{c}
                </p>
              ))}
            </div>
          )}
        </div>


      </section>

      {reduced && (
        <section className="flex flex-col items-center gap-10 px-5 py-16">
          <ol className="max-w-xl space-y-2 text-[#5A6B64]">
            {CAPTIONS.map((c, i) => (
              <li key={c}><span className="mr-2 font-semibold text-[#226B54]">0{i + 1}</span>{c}</li>
            ))}
          </ol>
          <AuthPanel />
        </section>
      )}

      <LoginModal isOpen={showLoginModal} onClose={() => setShowLoginModal(false)} />
    </>
  );
}
