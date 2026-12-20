import { useEffect, useRef } from "react";
import { NavLink } from "react-router-dom";

import {
  LayoutDashboard,
  Database,
  Upload,
  ChartNoAxesCombined,
  Lightbulb,
  MessageSquare,
  FileText,
  X,
  ShieldCheck,
  WandSparkles,
  Workflow,
} from "lucide-react";

import BrandLogo from "../branding/BrandLogo";

const navigationGroups = [
  {
    title: "WORKSPACE",
    items: [
      {
        label: "Dashboard",
        href: "/",
        icon: LayoutDashboard,
      },
      {
        label: "Upload Data",
        href: "/upload",
        icon: Upload,
      },
      {
        label: "Datasets",
        href: "/datasets",
        icon: Database,
      },
    ],
  },
  {
    title: "ANALYTICS",
    items: [
      {
        label: "Analysis",
        href: "/analysis",
        icon: ChartNoAxesCombined,
      },
      {
        label: "Insights",
        href: "/insights",
        icon: Lightbulb,
      },
      {
        label: "Data Chat",
        href: "/chat",
        icon: MessageSquare,
      },
      {
        label: "Data Quality",
        href: "/quality",
        icon: ShieldCheck,
      },
      {
        label: "Data Cleaning",
        href: "/cleaning",
        icon: WandSparkles,
      },
      {
        label: "Data Transformations",
        href: "/transformations",
        icon: Workflow,
      },
    ],
  },
  {
    title: "MANAGEMENT",
    items: [
      {
        label: "Reports",
        href: "/reports",
        icon: FileText,
      },
    ],
  },
];

function NavigationItem({ item, onClose }) {
  const Icon = item.icon;

  return (
    <NavLink
      to={item.href}
      end={item.href === "/"}
      onClick={onClose}
      className={({ isActive }) =>
        `relative flex min-w-0 items-center gap-3 rounded-md px-3 py-2.5 text-[13px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dm-brand)] ${
          isActive
            ? "bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]"
            : "text-[var(--dm-text-secondary)] hover:bg-[var(--dm-surface-muted)] hover:text-[var(--dm-text-primary)]"
        }`
      }
    >
      {({ isActive }) => (
        <>
          {isActive && (
            <span
              aria-hidden="true"
              className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r-full bg-[var(--dm-brand)]"
            />
          )}

          <Icon
            size={17}
            strokeWidth={1.8}
            aria-hidden="true"
            className="shrink-0"
          />

          <span className="min-w-0 truncate">
            {item.label}
          </span>
        </>
      )}
    </NavLink>
  );
}

function NavigationGroup({ group, onClose }) {
  const headingId =
    `navigation-${group.title.toLowerCase()}`;

  return (
    <section aria-labelledby={headingId}>
      <h2
        id={headingId}
        className="mb-3 px-3 text-[10px] font-semibold tracking-wider text-[var(--dm-text-muted)]"
      >
        {group.title}
      </h2>

      <div className="space-y-1">
        {group.items.map((item) => (
          <NavigationItem
            key={item.href}
            item={item}
            onClose={onClose}
          />
        ))}
      </div>
    </section>
  );
}

export default function Sidebar({
  isOpen,
  onClose,
}) {
  const closeButtonRef = useRef(null);

  // Focus the mobile close button.
  useEffect(() => {
    if (!isOpen) return;

    const desktopMediaQuery =
      window.matchMedia("(min-width: 768px)");

    if (desktopMediaQuery.matches) {
      return;
    }

    const previouslyFocused =
      document.activeElement;

    closeButtonRef.current?.focus();

    return () => {
      if (
        previouslyFocused instanceof HTMLElement &&
        document.contains(previouslyFocused)
      ) {
        previouslyFocused.focus();
      }
    };
  }, [isOpen]);

  // Prevent background scrolling on mobile.
  useEffect(() => {
    if (!isOpen) return;

    const desktopMediaQuery =
      window.matchMedia("(min-width: 768px)");

    const previousOverflow =
      document.body.style.overflow;

    function synchronizeScrollLock() {
      document.body.style.overflow =
        desktopMediaQuery.matches
          ? previousOverflow
          : "hidden";
    }

    synchronizeScrollLock();

    desktopMediaQuery.addEventListener(
      "change",
      synchronizeScrollLock
    );

    return () => {
      document.body.style.overflow =
        previousOverflow;

      desktopMediaQuery.removeEventListener(
        "change",
        synchronizeScrollLock
      );
    };
  }, [isOpen]);

  return (
    <>
      {/* Mobile overlay */}
      {isOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          tabIndex={-1}
          onClick={onClose}
          className="fixed inset-0 z-40 bg-slate-900/35 md:hidden"
        />
      )}

      {/* Application sidebar */}
      <aside
        id="application-sidebar"
        aria-label="Application sidebar"
        className={`fixed inset-y-0 left-0 z-50 flex h-dvh w-[248px] max-w-[85vw] flex-col border-r border-[var(--dm-border)] bg-white transition-transform duration-200 ease-in-out motion-reduce:transition-none md:visible md:max-w-none md:translate-x-0 ${
          isOpen
            ? "visible translate-x-0 shadow-xl md:shadow-none"
            : "invisible -translate-x-full"
        }`}
      >
        {/* Brand header */}
        <div className="flex h-[72px] shrink-0 items-center justify-between gap-2 border-b border-[var(--dm-border)] px-5">
          <NavLink
            to="/"
            onClick={onClose}
            aria-label="DataMind AI dashboard"
            className="min-w-0 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dm-brand)]"
          >
            <BrandLogo size={38} />
          </NavLink>

          <button
            ref={closeButtonRef}
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="shrink-0 rounded-md p-1.5 text-[var(--dm-text-muted)] transition-colors hover:bg-[var(--dm-surface-muted)] hover:text-[var(--dm-text-primary)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--dm-brand)] md:hidden"
          >
            <X
              size={19}
              aria-hidden="true"
            />
          </button>
        </div>

        {/* Scrollable navigation */}
        <nav
          aria-label="Main navigation"
          className="min-h-0 flex-1 space-y-7 overflow-y-auto overscroll-contain px-4 py-6"
        >
          {navigationGroups.map((group) => (
            <NavigationGroup
              key={group.title}
              group={group}
              onClose={onClose}
            />
          ))}
        </nav>

        {/* Product information */}
        <div className="shrink-0 border-t border-[var(--dm-border)] p-4">
          <div className="rounded-lg border border-[var(--dm-border)] bg-[var(--dm-surface-muted)] p-3">
            <div className="flex items-center gap-2">
              <BrandLogo
                size={28}
                showText={false}
              />

              <div className="min-w-0">
                <p className="text-xs font-semibold text-[var(--dm-text-primary)]">
                  DataMind AI
                </p>

                <p className="text-[10px] text-[var(--dm-text-secondary)]">
                  Analytics workspace
                </p>
              </div>
            </div>

            <p className="mt-3 text-[11px] leading-5 text-[var(--dm-text-secondary)]">
              Transform raw data into meaningful
              insights and actionable decisions.
            </p>

            <div className="mt-3 flex items-center justify-between border-t border-[var(--dm-border)] pt-3">
              <span className="text-[10px] text-[var(--dm-text-muted)]">
                Product version
              </span>

              <span className="rounded border border-[var(--dm-border)] bg-white px-2 py-0.5 text-[10px] font-medium text-[var(--dm-text-secondary)]">
                v1.0.0
              </span>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}