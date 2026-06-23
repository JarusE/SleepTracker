import React, { useState } from 'react'
import { useLanguage } from '../../contexts/LanguageContext'
import './AiExpandableBlock.css'

function AiExpandToggle({ open, setOpen }) {
  const { t } = useLanguage()
  return (
    <button
      type="button"
      className="ai-expand-toggle"
      onClick={() => setOpen((v) => !v)}
      aria-expanded={open}
      aria-label={open ? t('aiCollapse') : t('aiShowFull')}
      title={open ? t('aiCollapse') : t('aiShowFull')}
    >
      {open ? (
        <svg className="ai-expand-toggle-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M18 15l-6-6-6 6"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      ) : (
        <svg className="ai-expand-toggle-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M6 9l6 6 6-6"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      )}
    </button>
  )
}

/**
 * Collapsed: summary. Expanded: children (full AI content).
 * If not expandable, shows summary and children stacked without toggle.
 * Optional panelHeader: title row with toggle on the right (e.g. card h2).
 * Optional beforeBody: content between header and summary (notices, KPIs).
 */
function AiExpandableBlock({
  summary,
  children,
  expandable = true,
  className = '',
  panelHeader = null,
  beforeBody = null,
}) {
  const [open, setOpen] = useState(false)
  const shortText = (summary || '').trim()
  const usePanelHeader = Boolean(
    panelHeader && expandable && children
  )

  if (!shortText && !children) {
    return null
  }

  if (!expandable || !children) {
    return (
      <div className={`ai-expandable ${className}`.trim()}>
        {shortText ? <div className="ai-expandable-body">{shortText}</div> : null}
        {children}
      </div>
    )
  }

  if (usePanelHeader) {
    return (
      <div
        className={`ai-expandable ai-expandable--expandable ai-expandable--with-panel-header ${className}`.trim()}
      >
        <div className="ai-expandable-panel-header">
          <div className="ai-expandable-panel-header-start">{panelHeader}</div>
          <AiExpandToggle open={open} setOpen={setOpen} />
        </div>
        {beforeBody}
        <div className="ai-expandable-inner">
          {!open && shortText ? (
            <div className="ai-expandable-body">{shortText}</div>
          ) : null}
          {open ? <div className="ai-expandable-body ai-expandable-full">{children}</div> : null}
        </div>
      </div>
    )
  }

  return (
    <div className={`ai-expandable ai-expandable--expandable ${className}`.trim()}>
      <div className="ai-expandable-inner">
        {!open && shortText ? (
          <div className="ai-expandable-body">{shortText}</div>
        ) : null}
        {open ? <div className="ai-expandable-body ai-expandable-full">{children}</div> : null}
      </div>
      <AiExpandToggle open={open} setOpen={setOpen} />
    </div>
  )
}

export default AiExpandableBlock
