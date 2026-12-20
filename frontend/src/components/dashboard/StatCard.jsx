
export default function StatCard({
  title,
  value,
  description,
  icon: Icon,
}) {
  return (
    <div className="rounded-lg border border-[var(--dm-border)] bg-white p-5 shadow-[var(--dm-shadow-sm)]">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-[var(--dm-text-secondary)]">
          {title}
        </p>

        <div className="flex h-9 w-9 items-center justify-center rounded-md bg-[var(--dm-brand-subtle)] text-[var(--dm-brand)]">
          <Icon size={18} strokeWidth={1.8} />
        </div>
      </div>

      <h3 className="mt-5 text-2xl font-semibold tracking-tight text-[var(--dm-text-primary)]">
        {value}
      </h3>

      <p className="mt-1 text-xs text-[var(--dm-text-muted)]">
        {description}
      </p>
    </div>
  );
}
