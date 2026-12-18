import ReactMarkdown from 'react-markdown'

type MarkdownContentProps = {
  content: string
}

function MarkdownContent({ content }: MarkdownContentProps) {
  return (
    <div className="article-body">
      <ReactMarkdown
        components={{
          a: ({ href, children }) => {
            const external =
              typeof href === 'string' && /^https?:\/\//.test(href)
            return external ? (
              <a href={href} target="_blank" rel="noopener noreferrer">
                {children}
              </a>
            ) : (
              <a href={href}>{children}</a>
            )
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}

export default MarkdownContent
