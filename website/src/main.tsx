import React, { useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { BookOpen, Braces, Cpu } from "lucide-react";
import { DropdownNavigation } from "@/components/ui/dropdown-navigation";
import { SharedLayoutAnimation } from "@/components/ui/motion-shared-layout-animation";
import type { NavItem } from "@/components/ui/dropdown-navigation";
import "./style.css";

const navItems: NavItem[] = [
  {
    id: 1,
    label: "Layouts",
    link: "/catalog/index.html",
    subMenus: [
      {
        title: "ReceiptGen",
        items: [
          {
            label: "Browse layouts",
            description: "View and regenerate every receipt layout",
            icon: BookOpen,
          },
        ],
      },
    ],
  },
];

function PrinterSimulation() {
  const observer = useRef<ResizeObserver | null>(null);

  useEffect(() => () => observer.current?.disconnect(), []);

  return (
    <iframe
      className="block h-[36rem] w-full border-0"
      src="./printer.html"
      title="Receipt printer simulation"
      onLoad={({ currentTarget: frame }) => {
        observer.current?.disconnect();
        const printer = frame.contentDocument?.querySelector("main");
        if (!printer) return;

        const resize = () => {
          frame.style.height = Math.ceil(printer.getBoundingClientRect().height) + "px";
        };
        observer.current = new ResizeObserver(resize);
        observer.current.observe(printer);
        resize();
      }}
    />
  );
}

function App() {
  return (
    <main className="relative flex min-h-screen w-full flex-col items-center px-4 py-10">
      <DropdownNavigation navItems={navItems} />
      <section className="mx-auto grid min-h-[calc(100vh-9rem)] w-full max-w-7xl items-center gap-8 px-2 py-12 md:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] md:gap-10 md:px-8">
        <div className="md:-translate-y-4">
          <h1 className="hero-title" aria-label="ReceiptGen">
            <span>Receipt</span>
            <span>Gen<span className="hero-title-period">.</span></span>
          </h1>
          <p className="mt-6 max-w-md text-lg leading-relaxed text-muted-foreground">
            A Python SDK for reproducible, mockup-based receipt images.
          </p>
          <ul className="mt-8 max-w-md space-y-5 text-base leading-relaxed text-muted-foreground">
            <li className="flex items-start gap-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent text-foreground">
                <BookOpen aria-hidden="true" size={20} strokeWidth={1.6} />
              </span>
              <span><strong className="block text-foreground">Mockup layouts</strong>Explore distinct receipt families.</span>
            </li>
            <li className="flex items-start gap-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent text-foreground">
                <Cpu aria-hidden="true" size={20} strokeWidth={1.6} />
              </span>
              <span><strong className="block text-foreground">Seeded generation</strong>Recreate the same receipt from its seed.</span>
            </li>
            <li className="flex items-start gap-4">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-accent text-foreground">
                <Braces aria-hidden="true" size={20} strokeWidth={1.6} />
              </span>
              <span><strong className="block text-foreground">Python SDK</strong>Generate clean documents and opt into noise.</span>
            </li>
          </ul>
          <a
            className="mt-9 inline-flex rounded-full bg-primary px-5 py-3 text-sm font-medium text-white transition-opacity hover:opacity-80"
            href="/catalog/index.html"
          >
            Browse receipt layouts
          </a>
        </div>
        <PrinterSimulation />
      </section>
      <section aria-labelledby="featured-receipts" className="mx-auto w-full max-w-7xl px-2 pb-20 md:px-8">
        <div className="mb-7 max-w-xl">
          <p className="mb-2 text-sm font-medium text-muted-foreground">A closer look</p>
          <h2 id="featured-receipts" className="text-3xl font-semibold tracking-tight sm:text-4xl">Receipts for every checkout.</h2>
          <p className="mt-3 text-base leading-relaxed text-muted-foreground">Explore a few of the receipt styles you can generate.</p>
        </div>
        <SharedLayoutAnimation />
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
