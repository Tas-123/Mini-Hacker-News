import type { ReactNode } from 'react'

type EmptyStateProps = {
  icon?: string
  title: string
  message?: string
  titleAs?: 'h1' | 'h3'
  children?: ReactNode
}

function EmptyState({
  icon = '⌕',
  title,
  message,
  titleAs: TitleTag = 'h3',
  children,
}: EmptyStateProps) {
  return (
    <div className="empty-state">
      <span>{icon}</span>
      <TitleTag>{title}</TitleTag>
      {message && <p>{message}</p>}
      {children}
    </div>
  )
}

export default EmptyState
