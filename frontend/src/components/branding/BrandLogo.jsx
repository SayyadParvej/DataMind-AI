export default function BrandLogo({
  size = 36,
  showText = true,
  className = "",
}) {
  return (
    <div
      className={`flex min-w-0 items-center gap-3 ${className}`}
    >
      <img
        src={`${import.meta.env.BASE_URL}favicon.svg`}
        alt={showText ? "" : "DataMind AI"}
        width={size}
        height={size}
        draggable={false}
        className="shrink-0"
        style={{
          width: size,
          height: size,
        }}
      />

      {showText && (
        <div className="min-w-0">
          <p className="truncate text-base font-semibold tracking-tight text-[#172B4D]">
            DataMind AI
          </p>

          <p className="truncate text-[10px] font-medium tracking-wide text-[var(--dm-text-secondary)]">
            INTELLIGENT ANALYTICS
          </p>
        </div>
      )}
    </div>
  );
}