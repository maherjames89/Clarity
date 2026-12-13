// Idea test result (IdeaResult.dc.html): the verdict (Clarity's judgment), five rated factors, startup costs,
// nearby prices, what is still unknown, risks and cheap ways to test. Facts carry source chips from real URLs;
// a factor with no source says "thin evidence" out loud; missing costs show as Not found.
import { Link } from 'react-router'
import type { FeasibilityReport } from '../../api/types'
import { Page, PageHeader } from '../../components/AppShell'
import { Fact, NotFound, SourceChip, SourceLine } from '../../components/Facts'
import { FactLegend, Suggestion } from '../../components/Suggestion'
import { clip, money, shortDate } from '../../lib/format'
import { isMissing, SourceIndex } from '../../lib/sources'
import { paths } from '../../routes'
import type { SavedResult } from '../../state/saved'

function RatingBar({ rating, thin }: { rating: number; thin: boolean }) {
  return (
    <span className="rating" role="img" aria-label={`${rating} out of 5${thin ? ', thin evidence' : ''}`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span key={n} className={n <= rating ? (thin ? 'rating__on rating__on--thin' : 'rating__on') : undefined} />
      ))}
    </span>
  )
}

export function IdeaResult({ result }: { result: SavedResult<'feasibility'> }) {
  const report: FeasibilityReport = result.report
  const factors = report.factors ?? []
  const costs = report.costs ?? []
  const prices = report.local_prices ?? []
  const unknowns = report.unknowns ?? []
  const risks = report.risks ?? []
  const steps = report.next_steps ?? []

  // Number the sources in the order they are shown.
  const sources = new SourceIndex()
  factors.forEach((f) => sources.number(f.url))
  costs.forEach((c) => sources.number(c.url))
  prices.forEach((p) => sources.number(p.url))

  const nums = prices.map((p) => p.price).filter((p) => Number.isFinite(p))
  const lo = nums.length ? Math.min(...nums) : null
  const hi = nums.length ? Math.max(...nums) : null
  const unit = isMissing(report.price_unit) ? '' : report.price_unit

  return (
    <Page>
      <PageHeader
        title={clip(result.business.name)}
        lede={`Idea test · ${result.business.area} · checked ${shortDate(result.createdAt)}`}
        aside={
          <div className="head-actions">
            <FactLegend />
            <Link to={`${paths.idea}?change=${result.id}`} className="btn btn--quiet">
              Change the idea
            </Link>
          </div>
        }
      />

      <Suggestion as="section" label="Clarity's verdict" className="verdict">
        <div className="verdict__text">
          <p className="verdict__head">
            {report.verdict}. {report.headline}
          </p>
          <p>{report.verdict_reason}</p>
        </div>
        <div className="verdict__actions">
          <Link to={paths.planFor(result.id)} className="btn btn--primary btn--lg">
            Turn this into a business plan
          </Link>
          <Link to={paths.events} className="btn btn--outline btn--lg">
            Find a market to test it
          </Link>
        </div>
      </Suggestion>

      <section className="stack" style={{ gap: 12 }}>
        <div className="section-head">
          <h2 className="h2" style={{ fontSize: 22 }}>
            {factors.length === 5 ? 'Five factors' : 'Factors'}
          </h2>
          <span className="small" style={{ fontSize: 13 }}>
            Ratings are Clarity's judgement; the reasons link to sources
          </span>
        </div>
        {factors.length === 0 ? (
          <NotFound variant="box">No factors came back for this idea</NotFound>
        ) : (
          <div className="grid-cards" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
            {factors.map((f) => {
              const thin = sources.number(f.url) === 0
              return (
                <div key={f.factor} className={thin ? 'card factor factor--thin' : 'card factor'}>
                  <span className="factor__name">{f.factor}</span>
                  <RatingBar rating={f.rating} thin={thin} />
                  <span className="factor__text">
                    <b>{thin ? `${f.rating} of 5, thin evidence.` : `${f.rating} of 5.`}</b> {f.finding}
                    <SourceChip url={f.url} n={sources.number(f.url)} />
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </section>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 20, alignItems: 'flex-start' }}>
        <section className="stack" style={{ flex: '3 1 420px', minWidth: 0, gap: 12 }}>
          <h2 className="h2" style={{ fontSize: 22 }}>
            Startup costs found
          </h2>
          {costs.length === 0 ? (
            <NotFound variant="box">No startup costs were found in the sources</NotFound>
          ) : (
            <div className="table-wrap">
              <table className="t" style={{ minWidth: 380 }}>
                <thead>
                  <tr>
                    <th scope="col" style={{ width: '60%' }}>
                      Item
                    </th>
                    <th scope="col" style={{ textAlign: 'right' }}>
                      Cost
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {costs.map((c) => (
                    <tr key={c.item}>
                      <th scope="row">{c.item}</th>
                      <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                        <Fact value={c.estimate} url={c.url} sources={sources} missing="Not found" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <aside className="stack" style={{ flex: '2 1 300px', minWidth: 0, gap: 16 }}>
          <div className={nums.length ? 'card side-card' : 'card side-card side-card--missing'}>
            <h2 className="eyebrow">Nearby prices{unit ? ` · ${unit}` : ''}</h2>
            {lo === null || hi === null ? (
              <NotFound variant="box">No local prices found for the same unit</NotFound>
            ) : (
              <>
                <span className="big-number">{lo === hi ? money(lo) : `${money(lo)} – ${money(hi)}`}</span>
                <ul className="price-list">
                  {prices.map((p) => (
                    <li key={p.seller + p.url}>
                      <span>{p.seller}</span>
                      <span>
                        {money(p.price)}
                        <SourceChip url={p.url} n={sources.number(p.url)} />
                      </span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            {report.your_price != null && (
              <span className="small" style={{ fontSize: 13 }}>
                Your price, as you told us: {money(report.your_price)}
              </span>
            )}
            <span className="small" style={{ fontSize: 13, lineHeight: 1.5 }}>
              <Link to={paths.competitors}>See who sells nearby</Link>
            </span>
          </div>
          {unknowns.length > 0 && (
            <div className="card side-card side-card--missing">
              <h2 className="eyebrow">Still unknown</h2>
              {unknowns.map((u) => (
                <span key={u} style={{ fontSize: 14, lineHeight: 1.5 }}>
                  {u}
                </span>
              ))}
            </div>
          )}
        </aside>
      </div>

      {(risks.length > 0 || steps.length > 0) && (
        <div className="grid-cards" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 16 }}>
          {risks.length > 0 && (
            <Suggestion label="Clarity suggests · risks to plan for" as="section">
              <ul className="plain-list">
                {risks.map((r) => (
                  <li key={r}>{r}</li>
                ))}
              </ul>
            </Suggestion>
          )}
          {steps.length > 0 && (
            <Suggestion label="Clarity suggests · cheap ways to test it" as="section">
              <ul className="plain-list">
                {steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            </Suggestion>
          )}
        </div>
      )}

      <SourceLine items={sources.list()} />
    </Page>
  )
}
