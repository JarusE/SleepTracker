import React from 'react'

function BrandLogo({ compact = false }) {
  return (
    <div className={`brand-logo ${compact ? 'brand-logo-compact' : ''}`} aria-label="Sleep Tracker">
      <img
        src="/favicon.svg"
        alt=""
        width={32}
        height={32}
        className="brand-logo-icon"
        decoding="async"
      />
      {!compact && <span className="brand-logo-text">Sleep Tracker</span>}
    </div>
  )
}

export default BrandLogo

