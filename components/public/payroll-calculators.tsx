'use client';

/**
 * The payroll calculators (PF, ESI, gratuity, bonus, overtime and the 144-hour overtime cap), laid out the way the client's reference calculator is: an "Enter ..." card with a
 * note and a Calculate button, and a "... Breakdown" card with the headline figure, the lines and the total. The result shows what the last press of the button used, so a figure
 * never changes under the reader while they are still typing. Used on the public Calculators page and in the Employee portal. Nothing typed here is saved or sent.
 */
import { useId, useState, type FormEvent, type ReactNode } from 'react';
import { bonus, codeWages, epf, esi, esiCeilingFor, gratuity, overtime, overtimeDailyRated, overtimeHoursInWeek, overtimeQuarter } from '@/lib/calculators';
import { esiContributionPeriod } from '@/lib/payroll/statutory';
import { ESI_GUIDE, OVERTIME_GUIDE } from '@/lib/calculators/guides';
import { CalculatorGuide } from '@/components/public/calculator-guide';

const inr = (value: number) => `₹${value.toLocaleString('en-IN', { minimumFractionDigits: 0, maximumFractionDigits: 2 })}`;
const num = (value: string) => (value.trim() === '' || Number.isNaN(Number(value)) ? 0 : Number(value));
const FIELD = 'w-full rounded-lg border border-line bg-white px-3 py-2.5 text-sm text-ink focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-200';

/** The values being typed, and the values the last press of Calculate used. */
function useCalc<T extends Record<string, string>>(initial: T) {
  const [values, setValues] = useState(initial);
  const [shown, setShown] = useState(initial);
  return { v: values, shown, set: (key: keyof T) => (value: string) => setValues((current) => ({ ...current, [key]: value })), calculate: () => setShown(values) };
}

function Field({ label, value, onChange, hint, step = 'any' }: { label: string; value: string; onChange: (v: string) => void; hint?: string; step?: string }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="text-[13px] font-semibold text-ink-soft">{label}</label>
      <input id={id} type="number" inputMode="decimal" min={0} step={step} value={value} onChange={(event) => onChange(event.target.value)} className={`${FIELD} mt-1`} />
      {hint ? <p className="mt-1 text-[11px] leading-snug text-ink-muted">{hint}</p> : null}
    </div>
  );
}

function Pick({ label, value, onChange, options, hint }: { label: string; value: string; onChange: (v: string) => void; options: [string, string][]; hint?: string }) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="text-[13px] font-semibold text-ink-soft">{label}</label>
      <select id={id} value={value} onChange={(event) => onChange(event.target.value)} className={`${FIELD} mt-1`}>
        {options.map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select>
      {hint ? <p className="mt-1 text-[11px] leading-snug text-ink-muted">{hint}</p> : null}
    </div>
  );
}

function CalcLayout({ inputTitle, resultTitle, note, button, onCalculate, inputs, children }: {
  inputTitle: string; resultTitle: string; note?: ReactNode; button: string; onCalculate: () => void; inputs: ReactNode; children: ReactNode;
}) {
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <form onSubmit={(event: FormEvent) => { event.preventDefault(); onCalculate(); }} className="rounded-xl border border-line bg-white p-6 shadow-sm">
        <h2 className="text-lg font-bold text-ink">{inputTitle}</h2>
        <div className="mt-4 space-y-4">{inputs}</div>
        {note ? <p className="mt-4 text-sm leading-relaxed text-ink-muted"><strong className="font-semibold text-ink-soft">Note:</strong> {note}</p> : null}
        <button type="submit" className="mt-5 w-full rounded-lg bg-brand-600 px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-brand-700 focus:outline-none focus:ring-2 focus:ring-brand-200">{button}</button>
      </form>
      <div className="rounded-xl border border-line bg-white p-6 shadow-sm" aria-live="polite">
        <h2 className="text-lg font-bold text-ink">{resultTitle}</h2>
        <div className="mt-4 space-y-3">{children}</div>
      </div>
    </div>
  );
}

const Headline = ({ label, value }: { label: string; value: string }) => (
  <div className="rounded-lg bg-brand-50 px-4 py-3.5">
    <p className="text-sm text-ink-soft">{label}</p>
    <p className="mt-0.5 text-2xl font-bold tabular-nums text-brand-700">{value}</p>
  </div>
);

const Heading = ({ children }: { children: ReactNode }) => <p className="pt-1 text-sm font-bold text-ink">{children}</p>;

const Line = ({ label, value }: { label: string; value: string }) => (
  <div className="flex items-baseline justify-between gap-3 rounded-md bg-surface-muted px-3 py-2.5 text-sm text-ink-soft"><span>{label}</span><span className="font-semibold tabular-nums text-ink">{value}</span></div>
);

const TONES = { good: 'bg-emerald-50 text-emerald-700', warn: 'bg-amber-50 text-amber-800', bad: 'bg-red-50 text-red-700' } as const;
const Total = ({ label, value, tone = 'good' }: { label: string; value: string; tone?: keyof typeof TONES }) => (
  <div className={`flex items-baseline justify-between gap-3 rounded-md px-3 py-2.5 text-sm font-bold ${TONES[tone]}`}><span>{label}</span><span className="tabular-nums">{value}</span></div>
);

const Plain = ({ children }: { children: ReactNode }) => <p className="rounded-md bg-surface-muted px-3 py-2.5 text-sm leading-relaxed text-ink-soft">{children}</p>;

/* ─────────────────────────────── PF ─────────────────────────────── */

const PF_CEILINGS: [string, string][] = [['25000', '₹25,000 (the PF wage ceiling)'], ['15000', '₹15,000 (the earlier ceiling)'], ['actual', 'No ceiling: on the actual wage']];

export function EpfCalculator() {
  const c = useCalc({ wage: '40000', ceiling: '25000' });
  const s = c.shown;
  const actual = s.ceiling === 'actual';
  const ceiling = actual ? 25000 : num(s.ceiling);
  const r = epf(num(s.wage), actual ? { onActualWage: true, ceiling } : { ceiling });
  return (
    <CalcLayout inputTitle="Enter Basic Salary" resultTitle="PF Breakdown" button="Calculate PF" onCalculate={c.calculate}
      note={<>12% of your basic salary + DA, capped at the PF wage ceiling of ₹25,000, is deducted as the employee&apos;s PF. The employer pays 12% (3.67% provident fund + 8.33% pension) and EDLI and administrative charges on top. Every amount is rounded to the nearest rupee, as the EPFO challan is. Choose the earlier ₹15,000 ceiling for a wage period before the ceiling was revised.</>}
      inputs={<><Field label="Monthly basic salary + DA (₹)" value={c.v.wage} onChange={c.set('wage')} /><Pick label="PF wage ceiling" value={c.v.ceiling} onChange={c.set('ceiling')} options={PF_CEILINGS} /></>}>
      <Headline label="Employee PF (12%)" value={inr(r.employee)} />
      <Line label="PF wages considered" value={inr(r.wagesConsidered)} />
      <Heading>Employer Contribution:</Heading>
      <Line label="EPF (3.67%)" value={inr(r.employerEpf)} />
      <Line label="EPS (8.33%)" value={inr(r.employerEps)} />
      <Line label="EDLI (0.5%)" value={inr(r.employerEdli)} />
      <Line label="Admin Charges (0.5%)" value={inr(r.employerAdmin)} />
      <Total label="Total Employer:" value={inr(r.employerCost)} />
      <Line label="Employee + employer, all together" value={inr(r.employee + r.employerCost)} />
    </CalcLayout>
  );
}

/* ─────────────────────────────── ESI ─────────────────────────────── */

export function EsiCalculator() {
  const c = useCalc({ basicDa: '16000', fixed: '0', excluded: '4000', category: 'general' });
  const s = c.shown;
  const disability = s.category === 'disability';
  const ceiling = esiCeilingFor(disability);
  const w = codeWages({ basicDa: num(s.basicDa), otherFixed: num(s.fixed), excluded: num(s.excluded) });
  const r = esi(w.wages, { ceiling });
  const now = new Date();
  const period = esiContributionPeriod(now.getFullYear(), now.getMonth() + 1);
  return (
    <CalcLayout inputTitle="Enter Monthly Wages" resultTitle="ESI Breakdown" button="Calculate ESI" onCalculate={c.calculate}
      note={<>ESI is worked on wages as the Code on Social Security defines them: basic + DA and the fixed allowances count; HRA, conveyance, overtime, commission and bonus do not, unless they are more than half of the total pay (the excess is added back). Wage ceiling ₹21,000 a month, ₹25,000 for a person with a disability. Employee 0.75% and employer 3.25%, each rounded up to the next rupee, paid by the 15th of the next month.</>}
      inputs={<>
        <Pick label="Employee" value={c.v.category} onChange={c.set('category')} options={[['general', 'General: ceiling ₹21,000'], ['disability', 'Person with a disability: ceiling ₹25,000']]} />
        <Field label="Basic + DA, with retaining allowance (₹ a month)" value={c.v.basicDa} onChange={c.set('basicDa')} />
        <Field label="Other fixed allowances that count as wages (₹)" value={c.v.fixed} onChange={c.set('fixed')} />
        <Field label="HRA, conveyance, overtime, commission, bonus (₹)" value={c.v.excluded} onChange={c.set('excluded')} hint="Payments that are not counted as wages" />
      </>}>
      <Headline label="Wages for ESI" value={inr(w.wages)} />
      <Line label="Total pay" value={inr(w.total)} />
      <Line label="Counted as wages" value={inr(w.counted)} />
      <Line label="Not counted" value={inr(w.excluded)} />
      <Line label="Added back (more than half of the pay)" value={inr(w.addBack)} />
      <Line label="ESI wage ceiling" value={inr(ceiling)} />
      {w.wages <= 0 ? <Plain>Enter the monthly wages to see the contribution.</Plain> : r.covered ? (
        <>
          <Heading>Contribution:</Heading>
          <Line label="Employee (0.75%)" value={inr(r.employee)} />
          <Line label="Employer (3.25%)" value={inr(r.employer)} />
          <Total label="Total ESI a month:" value={inr(r.total)} />
        </>
      ) : (
        <Plain>Wages of {inr(w.wages)} are above the {inr(ceiling)} ceiling, so ESI does not apply. An employee who was covered and crosses the ceiling during a contribution period stays covered to the end of that period (the current one is {period.label}).</Plain>
      )}
    </CalcLayout>
  );
}

/* ─────────────────────────────── gratuity and bonus ─────────────────────────────── */

export function GratuityCalculator() {
  const c = useCalc({ pay: '30000', years: '10', months: '0' });
  const s = c.shown;
  const r = gratuity(num(s.pay), num(s.years), num(s.months));
  return (
    <CalcLayout inputTitle="Enter Last Drawn Salary" resultTitle="Gratuity Breakdown" button="Calculate Gratuity" onCalculate={c.calculate}
      note={<>Gratuity = (Last drawn basic salary + DA) × 15 × years of service ÷ 26. It is payable after five years of continuous service; a part of a year above six months counts as a full year. It is paid up to the statutory cap.</>}
      inputs={<><Field label="Last drawn basic salary + DA (₹ a month)" value={c.v.pay} onChange={c.set('pay')} /><Field label="Completed years of service" value={c.v.years} onChange={c.set('years')} step="1" /><Field label="Extra months" value={c.v.months} onChange={c.set('months')} step="1" /></>}>
      <Headline label="Gratuity payable" value={inr(r.amount)} />
      <Line label="Last drawn basic + DA" value={inr(num(s.pay))} />
      <Line label="Years of service counted" value={String(r.yearsCounted)} />
      <Line label="Formula" value={`${inr(num(s.pay))} × 15 × ${r.yearsCounted} ÷ 26`} />
      <Total label={r.eligible ? 'Eligible for gratuity' : 'Not yet eligible (under five years)'} value={r.eligible ? 'Yes' : 'No'} tone={r.eligible ? 'good' : 'warn'} />
      {r.capped ? <Plain>The amount is limited to the statutory cap.</Plain> : null}
    </CalcLayout>
  );
}

export function BonusCalculator() {
  const c = useCalc({ wage: '20000', months: '12', ceiling: '7000', percent: '8.33' });
  const s = c.shown;
  const r = bonus(num(s.wage), num(s.months), { ceiling: num(s.ceiling), percent: num(s.percent) });
  return (
    <CalcLayout inputTitle="Enter Monthly Wage" resultTitle="Bonus Breakdown" button="Calculate Bonus" onCalculate={c.calculate}
      note={<>Worked on the monthly wage up to the calculation ceiling (₹7,000, or the minimum wage if that is higher), at 8.33% to 20%, for the months worked in the year.</>}
      inputs={<>
        <Field label="Monthly wage, basic + DA (₹)" value={c.v.wage} onChange={c.set('wage')} /><Field label="Months worked" value={c.v.months} onChange={c.set('months')} step="1" />
        <Field label="Calculation ceiling (₹)" value={c.v.ceiling} onChange={c.set('ceiling')} hint="7,000 or the minimum wage, whichever is higher" /><Field label="Bonus percentage" value={c.v.percent} onChange={c.set('percent')} hint="8.33 to 20" />
      </>}>
      <Headline label="Bonus payable" value={inr(r.payable)} />
      <Line label="Wage used" value={inr(r.wageUsed)} />
      <Line label="Bonus for a full year" value={inr(r.annual)} />
    </CalcLayout>
  );
}

/* ─────────────────────────────── overtime ─────────────────────────────── */

export function OvertimeCalculator() {
  const c = useCalc({ mode: 'monthly', wage: '26000', hours: '10', days: '26', shift: '8', multiple: '2', daily: '800', dayHours: '11', weekHours: '54' });
  const s = c.shown;
  const f = c.v.mode;
  const multiple = num(s.multiple) || 2;
  const monthly = overtime(num(s.wage), num(s.hours), { workingDays: num(s.days) || 26, shiftHours: num(s.shift) || 8, multiple });
  const weeklyHours = overtimeHoursInWeek(num(s.weekHours));
  const weekly = overtime(num(s.wage), weeklyHours, { workingDays: num(s.days) || 26, shiftHours: num(s.shift) || 8, multiple });
  const dailyRated = overtimeDailyRated(num(s.daily), num(s.dayHours), { normalHours: num(s.shift) || 8, multiple });
  return (
    <CalcLayout inputTitle="Enter Wages and Hours" resultTitle="Overtime Breakdown" button="Calculate Overtime" onCalculate={c.calculate}
      note={<>Overtime is paid at twice the ordinary rate of wages, which is basic + DA. Hourly rate = monthly wages ÷ 26 days ÷ 8 hours; for a daily-rated worker, the daily wage ÷ 8 hours. A daily-rated worker&apos;s overtime starts after 8 hours in a day, other workers&apos; after 48 hours in a week.</>}
      inputs={<>
        <Pick label="How is the worker paid?" value={c.v.mode} onChange={c.set('mode')} options={[['monthly', 'Monthly: overtime hours known'], ['weekly', 'Monthly: hours worked in a week (48-hour week)'], ['daily', 'Daily-rated: hours worked in a day']]} />
        {f === 'daily' ? (
          <>
            <Field label="Daily wage (₹)" value={c.v.daily} onChange={c.set('daily')} />
            <Field label="Hours worked in the day" value={c.v.dayHours} onChange={c.set('dayHours')} />
            <Field label="Normal hours in a day" value={c.v.shift} onChange={c.set('shift')} hint="8 for a daily-rated worker" />
          </>
        ) : (
          <>
            <Field label="Monthly basic + DA (₹)" value={c.v.wage} onChange={c.set('wage')} />
            {f === 'monthly' ? <Field label="Overtime hours" value={c.v.hours} onChange={c.set('hours')} /> : <Field label="Hours worked in the week" value={c.v.weekHours} onChange={c.set('weekHours')} hint="The first 48 hours are normal time" />}
            <Field label="Working days a month" value={c.v.days} onChange={c.set('days')} />
            <Field label="Normal hours in a day" value={c.v.shift} onChange={c.set('shift')} />
          </>
        )}
        <Field label="Rate multiple" value={c.v.multiple} onChange={c.set('multiple')} hint="Twice the ordinary rate is the minimum" />
      </>}>
      {s.mode === 'daily' ? (
        <>
          <Headline label="Overtime pay for the day" value={inr(dailyRated.amount)} />
          <Line label="Ordinary hourly rate" value={inr(dailyRated.hourly)} />
          <Line label="Overtime hours (over the normal day)" value={String(dailyRated.overtimeHours)} />
          <Line label={`Overtime rate per hour (×${multiple})`} value={inr(dailyRated.rate)} />
          <Total label="Pay for the day (wage + overtime):" value={inr(dailyRated.dayTotal)} />
        </>
      ) : (
        <>
          <Headline label="Overtime pay" value={inr(s.mode === 'weekly' ? weekly.amount : monthly.amount)} />
          <Line label="Ordinary hourly rate" value={inr(monthly.hourly)} />
          <Line label={`Overtime rate per hour (×${multiple})`} value={inr(monthly.rate)} />
          <Line label="Overtime hours" value={String(s.mode === 'weekly' ? weeklyHours : num(s.hours))} />
          <Total label="Overtime pay:" value={inr(s.mode === 'weekly' ? weekly.amount : monthly.amount)} />
        </>
      )}
      {multiple < 2 ? <Total tone="bad" label="Below the minimum rate" value="Use at least ×2" /> : null}
    </CalcLayout>
  );
}

export function OvertimeCapCalculator() {
  const c = useCalc({ m1: '40', m2: '48', m3: '50', cap: '144' });
  const s = c.shown;
  const cap = num(s.cap) > 0 ? num(s.cap) : 144;
  const q = overtimeQuarter([num(s.m1), num(s.m2), num(s.m3)], cap);
  const tone = q.status === 'over' ? 'bad' : q.status === 'near' ? 'warn' : 'good';
  const words = q.status === 'over' ? `Over the cap by ${q.over} hours` : q.status === 'near' ? `Near the cap: ${q.remaining} hours left` : `Within the cap: ${q.remaining} hours left`;
  return (
    <CalcLayout inputTitle="Enter Overtime Hours of the Quarter" resultTitle="Quarterly Cap Check" button="Check the cap" onCalculate={c.calculate}
      note={<>Overtime is limited to 144 hours in a calendar quarter (Jan-Mar, Apr-Jun, Jul-Sep, Oct-Dec), and only with the worker&apos;s consent. A state may set a lower cap: type it in the last box. Check the running total every week, not only at the month end.</>}
      inputs={<>
        <Field label="Overtime hours, first month" value={c.v.m1} onChange={c.set('m1')} /><Field label="Overtime hours, second month" value={c.v.m2} onChange={c.set('m2')} />
        <Field label="Overtime hours, third month" value={c.v.m3} onChange={c.set('m3')} /><Field label="Cap for the quarter (hours)" value={c.v.cap} onChange={c.set('cap')} hint="144 under the Central Rules" />
      </>}>
      <Headline label="Overtime this quarter" value={`${q.total} hours`} />
      <Line label="Cap for the quarter" value={`${cap} hours`} />
      <Line label="Hours left" value={`${q.remaining} hours`} />
      <Line label="Hours over the cap" value={`${q.over} hours`} />
      <Total tone={tone} label={words} value={q.status === 'over' ? 'Stop overtime' : q.status === 'near' ? 'Plan carefully' : 'Fine'} />
    </CalcLayout>
  );
}

/** The overtime tool: the calculator, the quarterly cap check and the notes. */
export function OvertimeTool() {
  return <div className="space-y-6"><OvertimeCalculator /><OvertimeCapCalculator /><CalculatorGuide guide={OVERTIME_GUIDE} /></div>;
}

/** The ESI tool: the calculator and the notes. */
export function EsiTool() {
  return <div className="space-y-6"><EsiCalculator /><CalculatorGuide guide={ESI_GUIDE} /></div>;
}
