import EmptyState from './EmptyState'

type LoadingStateProps = {
  title?: string
  message?: string
  titleAs?: 'h1' | 'h3'
}

function LoadingState({
  title = 'Loading...',
  message,
  titleAs,
}: LoadingStateProps) {
  return <EmptyState icon="⌕" title={title} message={message} titleAs={titleAs} />
}

export default LoadingState
