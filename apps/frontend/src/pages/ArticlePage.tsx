
import { useParams, Link } from 'react-router-dom'
import { articles } from '../data/articles'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function ArticlePage() {
  const { slug } = useParams()

  const article = articles.find(
    (item) =>
      item.title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') === slug,
  )

  if (!article) {
    return (
      <>
        <Header />
        <main className="content-section">
          <h2>Article not found</h2>
          <Link to="/">Back to homepage</Link>
        </main>
        <Footer />
      </>
    )
  }

  return (
    <>
      <Header />
      <main className="content-section">
        <Link to="/">← Back to news</Link>

        <article className="featured-article">
          <div className={`article-art ${article.theme}`}>
            <span>{article.icon}</span>
          </div>

          <div className="featured-info">
            <div className="article-meta">
              <span className="article-category">{article.category}</span>
              <span>{article.time}</span>
            </div>

            <h1>{article.title}</h1>
            <p>{article.excerpt}</p>

            <div className="article-footer">
              <span>{article.author}</span>
              <span>{article.readTime}</span>
            </div>
          </div>
        </article>
      </main>
      <Footer />
    </>
  )
}

export default ArticlePage
