// Shown when an event page has no photo. Always captioned as an illustration so it can't pass for a photo.
export function MarketIllustration() {
  return (
    <svg viewBox="0 0 300 260" preserveAspectRatio="xMidYMax slice" role="img" aria-label="Illustration: a market hall under string lights">
      <path d="M0 50 Q 75 95 150 50 T 300 50" fill="none" stroke="#5C6E8C" strokeWidth="1.5" />
      <g fill="#F6C66B">
        {[
          [25, 60],
          [60, 74],
          [100, 74],
          [135, 58],
          [170, 58],
          [205, 74],
          [245, 74],
          [280, 60],
        ].map(([cx, cy]) => (
          <circle key={cx} cx={cx} cy={cy} r="4" />
        ))}
      </g>
      <g fill="#344867">
        <rect x="15" y="190" width="70" height="70" />
        <rect x="95" y="175" width="110" height="85" />
        <rect x="215" y="190" width="70" height="70" />
      </g>
      <g fill="#E8795A">
        <path d="M15 190 L50 172 L85 190z" />
        <path d="M215 190 L250 172 L285 190z" />
      </g>
      <path d="M95 175 L150 150 L205 175z" fill="#7FD1AE" />
    </svg>
  )
}
