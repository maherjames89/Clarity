// Competitors result (Competitors.dc.html): the price check, the competitors table, the pitch, gaps and
// channels. Prices are facts with a chip to the page they came from; "not found" shows as Not published; a price
// that is only the closest match is labelled as Clarity's call. Gaps are suggestions: the evidence stays a fact
// outside the indigo block. The backend compares one item, so there are no item tabs (see the report).
import { Link } from 'react-router'
import type { Competitor, CompetitorsReport } from '../../api/types'
import { Page, PageHeader } from '../../components/AppShell'
import { Fact, NotFound, SourceChip, SourceLine, WithPlaceholders } from '../../components/Facts'
import { FactLegend, Suggestion } from '../../components/Suggestion'
import { Tag } from '../../components/Tag'
import { money, plural, shortDate } from '../../lib/format'
import { isMissing, SourceIndex } from '../../lib/sources'
import { paths } from '../../routes'
import type { SavedResult } from '../../state/saved'

type Kind = 'same' | 'close' | 'none' | 'np'

/** What a competitor's price text says: a same-item price, only the closest match, not on the menu, or no price. */
function priceKind(price: string): Kind {
  if (isMissing(price)) return 'np'
  if (/not on (their |the )?menu|doesn.t (sell|offer)|not sold/i.test(price)) return 'none'
  if (/closest|similar item/i.test(price)) return 'close'
  return 'same'
}

function amount(text: string): number | null {
  const m = text.match(/(\d+(?:[.,]\d+)?)/)
  return m ? parseFloat(m[1].replace(',', '.')) : null
}

const POSITION: Record<string, string> = {
  below: 'Your price is below the nearby range.',
  'in line': 'Your price is in line with nearby prices.',
  above: 'Your price is above the nearby range.',
}

function PriceBar({ prices, you }: { prices: { label: string; value: number }[]; you: number | null }) {
  const all = [...prices.map((p) => p.value), ...(you == null ? [] : [you])]
  const lo = Math.min(...all)
  const hi = Math.max(...all)
  const at = (v: number) => (hi === lo ? 50 : ((v - lo) / (hi - lo)) * 100)
  return (
    <div className="pbar" aria-hidden="true">
      <div className="pbar__track" />
      {prices.map((p, i) => (
        <span key={p.label + i} className="pbar__dot" title={`${p.label}: ${money(p.value)}`} style={{ left: `${at(p.value)}%` }} />
      ))}
      {you != null && (
        <span className="pbar__you" style={{ left: `${at(you)}%` }}>
          <span>You {money(you)}</span>
          <span />
        </span>
      )}
      <span className="pbar__end pbar__end--lo">{money(lo)}</span>
      <span className="pbar__end pbar__end--hi">{money(hi)}</span>
    </div>
  )
}

function PriceCell({ c, kind, sources }: { c: Competitor; kind: Kind; sources: SourceIndex }) {
  if (kind === 'np') return <NotFound>Not published</NotFound>
  if (kind === 'none') return <NotFound>Not on menu</NotFound>
  return (
    <div className="pc">
      <span>
        <span className={kind === 'close' ? 'm-close' : 'm-same'}>{c.price}</span>
        <SourceChip url={c.url} n={sources.number(c.url)} />
      </span>
      {kind === 'close' ? <span className="tag">Closest match, Clarity's call</span> : <span className="tag">Same item</span>}
    </div>
  )
}

export function CompetitorsResult({ result }: { result: SavedResult<'competitors'> }) {
  const report: CompetitorsReport = result.report
  const competitors = report.competitors ?? []
  const gaps = report.gaps ?? []
  const channels = report.channels ?? []
  const check = report.price_check
  const item = isMissing(report.compared_item) ? '' : report.compared_item

  const kinds = competitors.map((c) => priceKind(c.price))
  const same = competitors.filter((_, i) => kinds[i] === 'same')
  const bar = same.flatMap((c) => {
    const v = amount(c.price)
    return v == null ? [] : [{ label: c.name, value: v }]
  })
  const you = isMissing(check.owner_price) ? null : amount(check.owner_price)
  const enough = bar.length >= 2 && check.position !== 'unknown'

  // Number the sources in the order they are shown.
  const sources = new SourceIndex()
  same.forEach((c) => sources.number(c.url))
  competitors.forEach((c, i) => (kinds[i] === 'close' ? sources.number(c.url) : 0))
  gaps.forEach((g) => sources.number(g.url))
  channels.forEach((c) => sources.number(c.url))
  const overviewUrls = report.overview_sources ?? []
  if (!isMissing(report.overview)) overviewUrls.forEach((u) => sources.number(u))

  return (
    <Page gap={28}>
      <PageHeader
        title={`Competitors near ${result.business.area}`}
        lede={`${plural(competitors.length, 'competitor')} · checked ${shortDate(result.createdAt)}`}
        aside={
          <div className="head-actions">
            <FactLegend />
            <Link to={`${paths.competitors}?change=${result.id}`} className="btn btn--quiet">
              Run again
            </Link>
          </div>
        }
      />

      {!isMissing(report.summary) && (
        <Suggestion label="Clarity suggests · the market in brief">
          <p style={{ fontSize: 15 }}>{report.summary}</p>
        </Suggestion>
      )}

      <section className="card card--pad stack" style={{ gap: 18 }}>
        <div className="stack" style={{ gap: 8 }}>
          <h2 className="eyebrow">Price check{item ? ` · ${item}` : ''}</h2>
          <dl className="facts facts--wide">
            <dt>Nearby</dt>
            <dd>
              {isMissing(check.price_range) ? (
                <NotFound>Not found</NotFound>
              ) : (
                <>
                  <b>{check.price_range}</b>
                  {same.map((c) => (
                    <SourceChip key={c.url + c.name} url={c.url} n={sources.number(c.url)} />
                  ))}
                </>
              )}
            </dd>
            <dt>You</dt>
            <dd>
              {isMissing(check.owner_price) ? (
                <>
                  <NotFound>Not given</NotFound>{' '}
                  <Link to={`${paths.competitors}?change=${result.id}`} style={{ fontSize: 13 }}>
                    add your price to compare
                  </Link>
                </>
              ) : (
                <>
                  <b>{check.owner_price}</b> <span className="small">your own number</span>
                </>
              )}
            </dd>
          </dl>
        </div>

        {enough && <PriceBar prices={bar} you={you} />}

        {enough ? (
          <Suggestion>
            <p>
              <b>{POSITION[check.position] ?? ''}</b> {check.note}
            </p>
          </Suggestion>
        ) : (
          <div className="stack" style={{ gap: 8 }}>
            <Tag kind="conflict">Too few matches to judge</Tag>
            <p className="small" style={{ fontSize: 13 }}>
              {plural(same.length, 'same-item price')} found. Clarity needs at least 2, and your own price, to say where you stand.
            </p>
          </div>
        )}
      </section>

      <section className="stack" style={{ gap: 12 }}>
        <div className="stack" style={{ gap: 2 }}>
          <h2 className="h2" style={{ fontSize: 22 }}>
            {plural(competitors.length, 'competitor')} nearby
          </h2>
          {item && <span className="small" style={{ fontSize: 13 }}>Prices shown for: {item}</span>}
        </div>
        {competitors.length === 0 ? (
          <NotFound variant="box">No competitors were found for this area</NotFound>
        ) : (
          <div className="table-wrap">
            <table className="t" style={{ minWidth: 720 }}>
              <thead>
                <tr>
                  <th scope="col" style={{ width: '20%' }}>Competitor</th>
                  <th scope="col" style={{ width: '24%' }}>Their price for the item</th>
                  <th scope="col" style={{ width: '18%' }}>Sells</th>
                  <th scope="col" style={{ width: '19%' }}>Customers praise</th>
                  <th scope="col" style={{ width: '19%' }}>Customers complain</th>
                </tr>
              </thead>
              <tbody>
                {competitors.map((c, i) => (
                  <tr key={c.name + c.url}>
                    <th scope="row">{c.name}</th>
                    <td>
                      <PriceCell c={c} kind={kinds[i]} sources={sources} />
                    </td>
                    <td>{isMissing(c.sells) ? <NotFound>Not found</NotFound> : c.sells}</td>
                    <td>{isMissing(c.praise) ? <NotFound>Not enough reviews</NotFound> : c.praise}</td>
                    <td>{isMissing(c.complaints) ? <NotFound>Not enough reviews</NotFound> : c.complaints}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <div className="grid-cards" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 16, alignItems: 'start' }}>
        {(!isMissing(report.pitch) || !isMissing(report.next_step)) && (
          <Suggestion as="section" label="Clarity suggests · your pitch" className="pitch">
            {!isMissing(report.pitch) && (
              <p className="pitch__line">
                "<WithPlaceholders text={report.pitch} />"
              </p>
            )}
            {!isMissing(report.next_step) && (
              <div className="pitch__step">
                <span>This week</span>
                <span>
                  <WithPlaceholders text={report.next_step} />
                </span>
              </div>
            )}
            {!isMissing(report.pitch) && <Link to={paths.events}>Use this angle when you email organizers</Link>}
          </Suggestion>
        )}

        <section className="stack" style={{ gap: 10 }}>
          <h2 className="h2" style={{ fontSize: 20 }}>
            Gaps you could fill
          </h2>
          {gaps.length === 0 ? (
            <NotFound variant="box">No gap in the sources was clear enough to list</NotFound>
          ) : (
            gaps.map((g) => (
              <div key={g.gap} className="card gap-card">
                <p className="small" style={{ fontSize: 13, lineHeight: 1.5 }}>
                  What the sources show: <Fact value={g.evidence} url={g.url} sources={sources} missing="Not found" />
                </p>
                <Suggestion label="Clarity suggests · a gap">
                  <p>
                    <b>{g.gap}.</b> {g.move}
                  </p>
                </Suggestion>
              </div>
            ))
          )}
        </section>

        <section className="stack" style={{ gap: 10 }}>
          <h2 className="h2" style={{ fontSize: 20 }}>
            Where locals look
          </h2>
          {channels.length === 0 ? (
            <NotFound variant="box">No place with sourced evidence was found</NotFound>
          ) : (
            <div className="list-card rows">
              {channels.map((c) => (
                <div key={c.channel} className="channel">
                  <b>{c.channel}</b>
                  <span>
                    {c.why}
                    <SourceChip url={c.url} n={sources.number(c.url)} />
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {!isMissing(report.overview) && (
        <section className="card card--pad stack" style={{ gap: 8 }}>
          <h2 className="eyebrow">Local demand · deep research</h2>
          <p style={{ lineHeight: 1.55 }}>
            {report.overview}
            {overviewUrls.map((u) => (
              <SourceChip key={u} url={u} n={sources.number(u)} />
            ))}
          </p>
        </section>
      )}

      <SourceLine items={sources.list()} />
    </Page>
  )
}
