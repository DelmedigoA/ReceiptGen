import { useState } from "react";
import type { ElementType } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown } from "lucide-react";

export type NavItem = {
  id: number;
  label: string;
  subMenus?: {
    title: string;
    items: {
      label: string;
      description: string;
      icon: ElementType;
    }[];
  }[];
  link?: string;
};

type Props = { navItems: NavItem[] };

export function DropdownNavigation({ navItems }: Props) {
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [isHover, setIsHover] = useState<number | null>(null);

  return (
    <nav aria-label="Main navigation" className="nav-scroll relative flex w-fit flex-col items-center justify-center gap-5 max-md:w-full max-md:items-start max-md:overflow-x-auto">
      <ul className="relative mx-auto flex w-max items-center space-x-0 max-md:mx-0">
        {navItems.map((navItem) => {
          const hasSubmenu = Boolean(navItem.subMenus?.length);
          const isOpen = openMenu === navItem.label;

          return (
            <li
              key={navItem.label}
              className="relative"
              onMouseEnter={() => hasSubmenu && setOpenMenu(navItem.label)}
              onMouseLeave={() => setOpenMenu(null)}
            >
              <button
                type="button"
                aria-haspopup={hasSubmenu ? "true" : undefined}
                aria-expanded={hasSubmenu ? isOpen : undefined}
                className="group relative flex cursor-pointer items-center justify-center gap-1 px-4 py-1.5 text-sm text-muted-foreground transition-colors duration-300 hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                onMouseEnter={() => setIsHover(navItem.id)}
                onMouseLeave={() => setIsHover(null)}
                onFocus={() => hasSubmenu && setOpenMenu(navItem.label)}
                onBlur={(event) => {
                  if (!event.currentTarget.parentElement?.contains(event.relatedTarget as Node)) {
                    setOpenMenu(null);
                  }
                }}
                onClick={(event) => {
                  if (hasSubmenu) {
                    const isTouch = (event.nativeEvent as PointerEvent).pointerType === "touch";
                    setOpenMenu(isTouch && isOpen ? null : navItem.label);
                  }
                }}
              >
                <span className="relative z-10">{navItem.label}</span>
                {hasSubmenu && (
                  <ChevronDown
                    aria-hidden="true"
                    className={`relative z-10 h-4 w-4 transition-transform duration-300 group-hover:rotate-180 ${isOpen ? "rotate-180" : ""}`}
                  />
                )}
                {(isHover === navItem.id || isOpen) && (
                  <motion.span
                    layoutId="hover-bg"
                    className="absolute inset-0 size-full rounded-full bg-primary/10"
                    transition={{ type: "spring", stiffness: 450, damping: 32 }}
                  />
                )}
              </button>

              <AnimatePresence>
                {isOpen && navItem.subMenus && (
                  <motion.div
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 6 }}
                    transition={{ duration: 0.16, ease: "easeOut" }}
                    className="absolute left-0 top-full z-30 w-auto pt-2 max-md:fixed max-md:left-4 max-md:top-[4.5rem] max-md:w-[calc(100vw-2rem)] max-md:overflow-x-auto"
                  >
                    <motion.div
                      className="w-max rounded-2xl border border-border bg-background p-4"
                      layoutId="menu"
                    >
                      <div className="flex w-max shrink-0 space-x-9 overflow-hidden">
                        {navItem.subMenus.map((sub) => (
                          <motion.section layout className="w-full" key={sub.title}>
                            <h2 className="mb-4 text-sm font-medium capitalize text-muted-foreground">
                              {sub.title}
                            </h2>
                            <ul className="space-y-6">
                              {sub.items.map((item) => {
                                const Icon = item.icon;
                                return (
                                  <li key={item.label}>
                                    <a
                                      href={navItem.link ?? "#"}
                                      className="group flex items-start space-x-3"
                                    >
                                      <span className="flex size-9 shrink-0 items-center justify-center rounded-md border border-border text-foreground transition-colors duration-300 group-hover:bg-accent group-hover:text-accent-foreground">
                                        <Icon aria-hidden="true" className="h-5 w-5 flex-none" />
                                      </span>
                                      <span className="w-max leading-5">
                                        <span className="block shrink-0 text-sm font-medium text-foreground">
                                          {item.label}
                                        </span>
                                        <span className="block shrink-0 text-xs text-muted-foreground transition-colors duration-300 group-hover:text-foreground">
                                          {item.description}
                                        </span>
                                      </span>
                                    </a>
                                  </li>
                                );
                              })}
                            </ul>
                          </motion.section>
                        ))}
                      </div>
                    </motion.div>
                  </motion.div>
                )}
              </AnimatePresence>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
