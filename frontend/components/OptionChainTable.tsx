"use client";

import { Fragment, useState, type ReactNode } from "react";
import type {
  ChainResponse,
  ChainRow,
  Moneyness,
  OptionLeg,
  UnderlyingQuote,
} from "@/lib/api";
import { cn } from "@/lib/cn";
import { DASH, fmtDecimal, fmtInt, fmtPercent } from "@/lib/format";
import Change from "./Change";
import Notice from "./Notice";

type ViewMode = "basic" | "greeks";

interface Column {
  key: string;
  label: string;
  hint: string;
  /** Only shown in the "greeks" view. */
  greeksOnly?: boolean;
  render: (leg: OptionLeg) => ReactNode;
  /** Cell tooltip with extra detail for that one contract. */
  title?: (leg: OptionLeg) => string | undefined;
}

const PRICE_SOURCE_LABEL = {
  mid: "میانگین خرید و فروش",
  last: "آخرین معامله",
  close: "قیمت پایانی",
} as const;

const COLUMN_WIDTH: Record<string, string> = {
  last: "w-[4.25rem]",
  chg: "w-[3.75rem]",
  spread: "w-[3.75rem]",
  ask: "w-[3.75rem]",
  bid: "w-[3.75rem]",
  iv: "w-[3.5rem]",
  delta: "w-[3.5rem]",
  gamma: "w-[3.75rem]",
  theta: "w-[3.75rem]",
  vega: "w-[3.75rem]",
  volume: "w-[4.25rem]",
  oi: "w-[4.5rem]",
  symbol: "w-48 min-w-[12rem]",
};

/**
 * Columns ordered from the strike price outwards to the outer edge.
 * The first column sits next to the strike; the last is at the outer edge.
 *
 * PUT side (left of strike): rendered in this order so the last price is
 * adjacent to the strike and the symbol is at the outer left edge.
 * CALL side (right of strike): rendered reversed so the last price is
 * adjacent to the strike and the symbol is at the outer right edge.
 */
const COLUMNS: Column[] = [
  {
    key: "last",
    label: "آخرین",
    hint: "آخرین قیمت معامله (ریال)؛ کم‌رنگ یعنی در نشست اخیر معامله نشده",
    render: (l) =>
      l.traded || l.last == null ? (
        <span className="font-semibold text-ink">{fmtInt(l.last)}</span>
      ) : (
        <span className="font-normal text-ink-soft">
          {fmtInt(l.last)}
        </span>
      ),
    title: (l) =>
      l.traded
        ? undefined
        : `${l.symbol}؛ در نشست اخیر معامله نشده، قیمت مربوط به نشست‌های قبل‌تر است`,
  },
  {
    key: "chg",
    label: "تغییر",
    hint: "درصد تغییر آخرین قیمت نسبت به دیروز",
    render: (l) => <Change value={l.change_pct} />,
  },
  {
    key: "spread",
    label: "اسپرد",
    hint: "اختلاف نسبی بهترین قیمت خرید و فروش نسبت به میانگین آن‌ها؛ فقط وقتی هر دو سمت دفتر پر است",
    greeksOnly: true,
    render: (l) => fmtPercent(l.spread_rel, 1),
  },
  {
    key: "ask",
    label: "فروش",
    hint: "بهترین قیمت سفارش فروش",
    render: (l) => fmtInt(l.ask),
    title: (l) => (l.ask_volume ? `حجم صف فروش: ${fmtInt(l.ask_volume)}` : undefined),
  },
  {
    key: "bid",
    label: "خرید",
    hint: "بهترین قیمت سفارش خرید",
    render: (l) => fmtInt(l.bid),
    title: (l) => (l.bid_volume ? `حجم صف خرید: ${fmtInt(l.bid_volume)}` : undefined),
  },
  {
    key: "iv",
    label: "IV",
    hint: "نوسان ضمنی سالانه (Implied Volatility)",
    render: (l) => fmtPercent(l.iv, 1),
    title: (l) =>
      l.price_source
        ? `محاسبه‌شده از ${PRICE_SOURCE_LABEL[l.price_source]}: ${fmtInt(l.price_used)} ریال` +
          (l.spread_rel == null ? "" : `؛ اسپرد خرید و فروش ${fmtPercent(l.spread_rel, 1)}`)
        : undefined,
  },
  {
    key: "delta",
    label: "دلتا",
    hint: "تغییر قیمت اختیار (ریال) به ازای یک ریال تغییر قیمت دارایی پایه",
    render: (l) => fmtDecimal(l.delta, 2),
  },
  {
    key: "gamma",
    label: "گاما (×۱۰⁻⁶)",
    hint: "تغییر دلتا به ازای یک ریال تغییر قیمت دارایی پایه؛ مقدار نمایش‌داده‌شده برابر گامای واقعی ضرب‌در یک‌میلیون است",
    greeksOnly: true,
    render: (l) => fmtDecimal(l.gamma == null ? null : l.gamma * 1_000_000, 2),
  },
  {
    key: "theta",
    label: "تتا",
    hint: "تغییر قیمت اختیار (ریال) با گذشت یک روز",
    greeksOnly: true,
    render: (l) => fmtDecimal(l.theta, 1),
  },
  {
    key: "vega",
    label: "وگا",
    hint: "تغییر قیمت اختیار (ریال) به ازای یک واحد درصد تغییر نوسان",
    greeksOnly: true,
    render: (l) => fmtDecimal(l.vega, 1),
  },
  {
    key: "volume",
    label: "حجم",
    hint: "حجم معاملات امروز (قرارداد)",
    render: (l) => fmtInt(l.volume),
  },
  {
    key: "oi",
    label: "موقعیت باز",
    hint: "موقعیت‌های باز (Open Interest)",
    render: (l) => fmtInt(l.open_interest),
    title: (l) =>
      l.oi_change == null
        ? undefined
        : `تغییر نسبت به دیروز: ${fmtInt(l.oi_change)}`,
  },
  {
    key: "symbol",
    label: "نماد",
    hint: "نماد کامل قرارداد؛ نشان کنار نماد کیفیت داده را مشخص می‌کند",
    render: (l) => (
      <span className="inline-flex items-center gap-1.5">
        <span aria-hidden className={cn("h-2 w-2 shrink-0 rounded-full", legStatusDot(l))} />
        {l.symbol}
        <span className="sr-only">، {legStatusLabel(l)}</span>
      </span>
    ),
  },
];

/** Background tint of a cell by moneyness. */
const MONEY_TINT: Record<Moneyness, string> = {
  ITM: "bg-itm",
  ATM: "bg-atm",
  OTM: "bg-otm",
};

/** Stronger border tint for moneyness. */
const MONEY_BORDER: Record<Moneyness, string> = {
  ITM: "border-itm-strong",
  ATM: "border-atm-strong",
  OTM: "border-otm-strong",
};

function isLegSubdued(leg: OptionLeg): boolean {
  const quality = leg.quality;
  return (
    !leg.traded ||
    quality === null ||
    quality.iv_quality !== "ok" ||
    quality.wide_spread ||
    quality.near_floor ||
    quality.no_book
  );
}

function legStatusLabel(leg: OptionLeg): string {
  if (!leg.traded) return "امروز معامله نشده";
  if (leg.quality === null) return "کیفیت داده نامشخص";
  return isLegSubdued(leg) ? "معامله‌شده با کیفیت پایین" : "معامله‌شده با کیفیت مناسب";
}

function legStatusDot(leg: OptionLeg): string {
  if (!leg.traded) return "bg-rule-strong";
  return isLegSubdued(leg) ? "bg-warn" : "bg-up";
}

function qualityReason(leg: OptionLeg): string | undefined {
  const reasons: string[] = [];
  const quality = leg.quality;
  if (!leg.traded) reasons.push("امروز معامله نشده؛ قیمت آخر ممکن است از نشست قبل مانده باشد");
  if (quality === null && leg.traded) reasons.push("پرچم‌های کیفیت داده در پاسخ موجود نیستند");
  if (quality?.no_price) reasons.push("هیچ قیمت قابل استفاده‌ای در داده نیست");
  if (quality?.wide_spread) reasons.push("فاصلهٔ خرید و فروش زیاد است");
  if (quality?.no_book) reasons.push("دفتر سفارش دوطرفه کامل نیست");
  if (quality?.near_floor) reasons.push("قیمت در محدودهٔ کف هشدار کیفیت است");
  if (quality?.price_not_mid) reasons.push("قیمت محاسبه از میانهٔ خرید و فروش نیست");
  if (quality?.iv_quality === "none") reasons.push("نوسان ضمنی محاسبه نشده است");
  if (quality?.iv_quality === "low" && reasons.length === 0) reasons.push("کیفیت نوسان ضمنی پایین است");
  return reasons.length ? reasons.join("؛ ") : undefined;
}

interface Props {
  /** The chain to show; null while loading. */
  data: ChainResponse | null;
  /** Latest error message. Without data it replaces the table, with data it becomes a warning. */
  error?: string | null;
}

export default function OptionChainTable({ data, error = null }: Props) {
  const [mode, setMode] = useState<ViewMode>("basic");

  if (!data) {
    return error ? <Notice tone="error">{error}</Notice> : <Skeleton />;
  }
  if (data.rows.length === 0) {
    return <Notice tone="info">برای این سررسید قراردادی پیدا نشد.</Notice>;
  }

  const columns = COLUMNS.filter((c) => mode === "greeks" || !c.greeksOnly);

  // In RTL (Persian): Put on the left, Strike in the centre, Call on the right.
  // The call side is rendered reversed so its last price sits next to the strike.
  const putColumns = columns;
  const callColumns = [...columns].reverse();
  const colSpan = columns.length * 2 + 1;

  // The band with the underlying price goes between the two strikes that surround it.
  const spot = data.underlying.price;
  const spotIndex =
    spot == null
      ? -1
      : (() => {
          const i = data.rows.findIndex((row) => row.strike > spot);
          return i === -1 ? data.rows.length : i;
        })();

  const riskFree = Number(data.params.risk_free_rate);
  const hasAtmRow = data.rows.some((row) => row.is_atm);
  const jumpToAtm = () => {
    const target = document.getElementById("option-chain-atm-strike");
    if (!target) return;
    target.scrollIntoView({ behavior: "smooth", block: "center", inline: "nearest" });
    target.focus({ preventScroll: true });
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Legend />
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={jumpToAtm}
            disabled={!hasAtmRow}
            aria-controls="option-chain-table-region"
            title="رفتن به سطر نزدیک‌ترین قیمت اعمال به دارایی پایه"
            className="inline-flex min-h-10 items-center rounded-md border border-rule-strong bg-panel px-3.5 py-2 text-[13px] font-medium text-ink transition-colors duration-150 hover:bg-ledger disabled:cursor-not-allowed disabled:opacity-50"
          >
            پرش به نزدیک‌ترین قیمت اعمال
          </button>
          <ModeToggle mode={mode} onChange={setMode} />
        </div>
      </div>

      {error && (
        <Notice tone="warn">
          ارتباط برقرار نیست؛ آخرین داده دریافت‌شده نمایش داده می‌شود. ({error})
        </Notice>
      )}

      <div
        id="option-chain-table-region"
        role="region"
        aria-label="جدول زنجیره قراردادها"
        className="max-h-[68vh] overflow-auto rounded-xl border border-rule bg-panel shadow-sm"
      >
        <table className="w-full table-fixed border-separate border-spacing-0 text-[13px]">
          <caption className="sr-only">
            زنجیره اختیار معامله {data.underlying.symbol}؛ اختیار خرید در سمت راست و اختیار فروش در سمت چپ، قیمت اعمال در مرکز
          </caption>
          <thead className="[&_tr]:sticky [&_tr]:top-0 [&_tr]:z-20">
            <tr>
              <th
                colSpan={putColumns.length}
                className="sticky top-0 z-10 h-10 whitespace-nowrap border-b border-b-rule border-t-2 border-t-itm-strong bg-itm px-3 text-center text-[12px] font-bold text-ink shadow-sticky"
              >
                اتخاذ فروش (Put)
              </th>
              <th
                rowSpan={2}
                scope="col"
                className="sticky top-0 z-30 whitespace-nowrap border-x border-b border-t-2 border-x-rule-strong border-b-rule border-t-ink bg-ledger px-4 text-center text-[13px] font-bold text-ink shadow-sticky"
                style={{ left: "50%", transform: "translateX(-50%)" }}
              >
                قیمت اعمال
              </th>
              <th
                colSpan={callColumns.length}
                className="sticky top-0 z-10 h-10 whitespace-nowrap border-b border-t-2 border-b-rule border-t-otm-strong bg-otm px-3 text-center text-[12px] font-bold text-ink shadow-sticky"
              >
                اتخاذ خرید (Call)
              </th>
            </tr>
            <tr>
              {putColumns.map((c) => (
                <HeaderCell key={`put-${c.key}`} column={c} />
              ))}
              {callColumns.map((c) => (
                <HeaderCell key={`call-${c.key}`} column={c} />
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row, i) => (
              <Fragment key={row.strike}>
                {i === spotIndex && (
                  <SpotRow underlying={data.underlying} colSpan={colSpan} />
                )}
                <ChainTr
                  row={row}
                  putColumns={putColumns}
                  callColumns={callColumns}
                />
              </Fragment>
            ))}
            {spotIndex === data.rows.length && (
              <SpotRow underlying={data.underlying} colSpan={colSpan} />
            )}
          </tbody>
        </table>
      </div>

      <div className="space-y-1.5 border-t border-rule pt-3">
        <p className="text-[12px] leading-6 text-ink-soft">
          قیمت‌ها به ریال و برای هر سهم‌اند؛ اندازه هر قرارداد{" "}
          {fmtInt(data.contract_size)} سهم است. نوسان ضمنی و یونانی‌ها با مدل بلک‌شولز و
          نرخ بدون ریسک {fmtPercent(riskFree, 0)} محاسبه شده‌اند.
        </p>
        <p className="text-[12px] leading-6 text-ink-soft">
          قیمت آخرِ کم‌رنگ یعنی قرارداد در نشست اخیر معامله نشده و قیمت مربوط به
          نشست‌های قبل‌تر است؛ این قیمت در محاسبه نوسان ضمنی به کار نمی‌رود و ستون تغییر
          برای آن خالی می‌ماند.
        </p>
      </div>
    </div>
  );
}

function HeaderCell({ column }: { column: Column }) {
  return (
    <th
      scope="col"
      title={column.hint}
      className={cn(
        "sticky top-10 z-20 h-9 whitespace-nowrap border-b border-rule bg-paper px-2 text-center text-[11px] font-medium text-ink-soft shadow-sticky",
        COLUMN_WIDTH[column.key],
      )}
    >
      {column.label}
    </th>
  );
}

function ChainTr({
  row,
  putColumns,
  callColumns,
}: {
  row: ChainRow;
  putColumns: Column[];
  callColumns: Column[];
}) {
  return (
    <tr className="group transition-colors duration-100 hover:bg-ledger/40">
      <SideCells leg={row.put} columns={putColumns} side="put" />
      <th
        id={row.is_atm ? "option-chain-atm-strike" : undefined}
        tabIndex={row.is_atm ? -1 : undefined}
        scope="row"
        className={cn(
          "sticky left-1/2 -translate-x-1/2 z-30 whitespace-nowrap border-x border-b border-x-rule-strong border-b-rule px-3.5 py-2.5 text-center font-bold tabular-nums text-ink transition-colors duration-100",
          row.is_atm ? "bg-atm-strong" : "bg-ledger group-hover:bg-ledger/80",
        )}
      >
        {fmtInt(row.strike)}
        {row.is_atm && (
          <span className="mt-0.5 block text-[10px] font-medium leading-3 text-ink-soft">
            سر به سر
          </span>
        )}
      </th>
      <SideCells leg={row.call} columns={callColumns} side="call" />
    </tr>
  );
}

/** All cells of one side. A strike can exist for only one side, then a single dash fills the gap. */
function SideCells({
  leg,
  columns,
  side,
}: {
  leg: OptionLeg | null;
  columns: Column[];
  side: "call" | "put";
}) {
  if (!leg) {
    return (
      <td
        colSpan={columns.length}
        className="border-b border-rule/70 bg-panel px-2 py-2 text-center text-ink-soft transition-colors duration-100 group-hover:bg-paper/50"
      >
        {DASH}
      </td>
    );
  }
  return (
    <>
      {columns.map((column) => {
        const tint = leg.moneyness ? MONEY_TINT[leg.moneyness] : "bg-panel";
        const border = leg.moneyness ? MONEY_BORDER[leg.moneyness] : "border-rule/70";
        const title = [column.title?.(leg), qualityReason(leg)]
          .filter((part): part is string => Boolean(part))
          .join("؛ ");
        const subdued = isLegSubdued(leg);
        return (
          <td
            key={`${side}-${column.key}`}
            title={title || undefined}
            className={cn(
              "whitespace-nowrap border-b px-2 py-2 text-center tabular-nums transition-all duration-100",
              subdued ? "text-ink-soft opacity-70" : "font-semibold text-ink",
              COLUMN_WIDTH[column.key],
              tint,
              border,
              "group-hover:bg-ledger/60 group-hover:shadow-[inset_0_0_0_9999px_rgba(23,28,25,0.03)]",
            )}
          >
            {column.render(leg)}
          </td>
        );
      })}
    </>
  );
}

/** Dark band that shows where the underlying trades relative to the strikes. */
function SpotRow({
  underlying,
  colSpan,
}: {
  underlying: UnderlyingQuote;
  colSpan: number;
}) {
  return (
    <tr aria-label="قیمت فعلی دارایی پایه">
      <td
        colSpan={colSpan}
        className="border-y border-ink bg-ink px-4 py-2 text-center text-white"
      >
        <span className="font-bold">{underlying.symbol}</span>
        <span className="mx-4 font-semibold tabular-nums">
          {fmtInt(underlying.price)} ریال
        </span>
        <Change value={underlying.change_pct} onDark />
      </td>
    </tr>
  );
}

function Legend() {
  const items = [
    { label: "در سود (ITM)", swatch: "bg-itm ring-itm-strong", status: false },
    { label: "سر به سر (ATM)", swatch: "bg-atm ring-atm-strong", status: false },
    { label: "در زیان (OTM)", swatch: "bg-otm ring-otm-strong", status: false },
    { label: "معامله‌شده و معتبر", swatch: "bg-up", status: true },
    { label: "معامله‌نشده یا کیفیت پایین", swatch: "bg-rule-strong", status: true },
  ];
  return (
    <ul
      className="flex flex-wrap items-center gap-x-4 gap-y-2 text-[12px] text-ink-soft"
      aria-label="راهنمای رنگ‌ها"
    >
      {items.map((item) => (
        <li key={item.label} className="flex items-center gap-1.5">
          <span
            aria-hidden
            className={cn(
              "inline-block ring-1 ring-inset",
              item.status ? "h-2.5 w-2.5 rounded-full" : "h-3.5 w-5 rounded-sm",
              item.swatch,
            )}
          />
          {item.label}
        </li>
      ))}
    </ul>
  );
}

function ModeToggle({
  mode,
  onChange,
}: {
  mode: ViewMode;
  onChange: (mode: ViewMode) => void;
}) {
  const options = [
    { value: "basic", label: "پایه" },
    { value: "greeks", label: "یونانی‌ها" },
  ] as const;
  return (
    <div
      role="group"
      aria-label="ستون‌های نمایش‌داده‌شده"
      className="inline-flex rounded-md border border-rule-strong bg-ledger p-0.5 text-[13px] shadow-xs"
    >
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={mode === option.value}
          onClick={() => onChange(option.value)}
          className={cn(
            "inline-flex min-h-10 items-center justify-center rounded-[4px] px-4 transition-colors duration-150",
            mode === option.value
              ? "bg-ink font-semibold text-white shadow-xs hover:bg-ink/90 focus-visible:outline-focus-on-dark"
              : "font-medium text-ink-soft hover:bg-panel/75 hover:text-ink active:bg-panel",
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

function Skeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="در حال بارگذاری"
      className="space-y-2 rounded-lg border border-rule bg-panel p-3 shadow-xs"
    >
      <div className="h-10 rounded-md bg-ledger motion-safe:animate-pulse" />
      <div className="space-y-1.5">
        {Array.from({ length: 8 }, (_, i) => (
          <div key={i} className="h-9 rounded-sm bg-paper motion-safe:animate-pulse" />
        ))}
      </div>
    </div>
  );
}
