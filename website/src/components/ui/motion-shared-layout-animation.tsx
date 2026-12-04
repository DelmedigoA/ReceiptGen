import { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";

const receipts = [
  { id: "thermal", label: "Grocery", description: "A classic grocery checkout", image: "./receipts/thermal.jpg" },
  { id: "produce", label: "Produce", description: "A neighborhood market receipt", image: "./receipts/produce.png" },
  { id: "fast-food", label: "Fast food", description: "A made-to-order food receipt", image: "./receipts/fast-food.jpg" },
] as const;

export function SharedLayoutAnimation() {
  const [selected, setSelected] = useState<(typeof receipts)[number]>(receipts[0]);
  const reduceMotion = useReducedMotion();

  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-white shadow-sm">
      <div className="flex flex-wrap gap-1 border-b border-border bg-accent/50 p-2" aria-label="Choose a receipt">
        {receipts.map((receipt) => (
          <button
            key={receipt.id}
            type="button"
            aria-pressed={receipt.id === selected.id}
            onClick={() => setSelected(receipt)}
            className="relative flex-1 rounded-xl px-3 py-3 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring aria-pressed:text-foreground"
          >
            {receipt.id === selected.id && (
              <motion.span
                layoutId={reduceMotion ? undefined : "receipt-selection"}
                className="absolute inset-0 rounded-xl bg-white shadow-sm"
                transition={{ type: "spring", stiffness: 500, damping: 38 }}
              />
            )}
            <span className="relative">{receipt.label}</span>
          </button>
        ))}
      </div>
      <div className="flex min-h-[30rem] items-center justify-center bg-accent/30 px-5 py-8 sm:min-h-[36rem]">
        <AnimatePresence mode="wait" initial={false}>
          <motion.figure
            key={selected.id}
            className="m-0 flex w-full flex-col items-center gap-5"
            initial={reduceMotion ? false : { y: 10, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={reduceMotion ? undefined : { y: -10, opacity: 0 }}
            transition={{ duration: reduceMotion ? 0 : 0.2 }}
          >
            <img
              src={selected.image}
              alt={`${selected.label} receipt example`}
              className="max-h-[27rem] max-w-full object-contain shadow-lg sm:max-h-[31rem]"
            />
            <figcaption className="text-center text-sm text-muted-foreground">{selected.description}</figcaption>
          </motion.figure>
        </AnimatePresence>
      </div>
    </div>
  );
}

export default SharedLayoutAnimation;
