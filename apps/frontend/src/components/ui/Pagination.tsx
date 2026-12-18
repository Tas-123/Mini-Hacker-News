type PaginationProps = {
  page: number
  totalPages: number
  onPageChange: (page: number) => void
  summary?: string
}

function Pagination({ page, totalPages, onPageChange, summary }: PaginationProps) {
  return (
    <div className="pagination">
      <span>{summary ?? `Page ${page} of ${totalPages}`}</span>
      <div>
        <button
          disabled={page === 1}
          onClick={() => onPageChange(page - 1)}
        >
          ← Previous
        </button>
        <button
          disabled={page === totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          Next →
        </button>
      </div>
    </div>
  )
}

export default Pagination
