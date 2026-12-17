
import { Link, useParams } from 'react-router-dom'
import { articles, categories } from '../data/articles'
import Header from '../components/layout/Header'
import Footer from '../components/layout/Footer'
import '../App.css'

function CategoryPage() {
  const { slug } = useParams()

  const category = categories.find(
    (item) =>
      item.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') === slug,
  )

  const categoryArticles = articles.filter(
    (article) => article.category === category,
  )

  if (!category || category === 'All News') {
    return (
      <>
        <Header />
        <main className="content-section">
          <h2>Category not found</h2>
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

        <div className="section-heading">
          <div>
            <div className="section-kicker">CATEGORY</div>
            <h1>{category}</h1>
            <p>Explore the latest stories in {category}.</p>
          </div>
          <span className="article-count">
            {categoryArticles.length} ARTICLES
          </span>
        </div>

        <div className="article-list">
          {categoryArticles.map((article) => {
            const articleSlug = article.title
              .toLowerCase()
              .replace(/[^a-z0-9]+/g, '-')
              .replace(/^-|-$/g, '')

            return (
              <Link
                to={`/article/${articleSlug}`}
                className="article-card"
                key={article.id}
              >
                <div className={`article-art ${article.theme}`}>
                  <span>{article.icon}</span>
                </div>

                <div className="article-content">
                  <div className="article-meta">
                    <span className="article-category">
                      {article.category}
                    </span>
                    <span>{article.time}</span>
                  </div>

                  <h3>{article.title}</h3>
                  <p>{article.excerpt}</p>

                  <div className="article-footer">
                    <span>{article.source}</span>
                    <span>{article.readTime}</span>
                  </div>
                </div>

                <span className="article-arrow">↗</span>
              </Link>
            )
          })}
        </div>
      </main>
      <Footer />
    </>
  )
}

export default CategoryPage
