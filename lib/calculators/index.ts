/**
 * The public calculators: payroll statutes, safety performance rates and environmental quantities. Pure functions, unit-tested by
 * `npx tsx scripts/test-calculators.ts`. Every statutory ceiling and rate is an argument with the usual value as its default, because they
 * are revised by notification: the page shows them as editable inputs and says so, and the results are estimates, not legal advice.
 */
import { overtimeCapStatus, STATUTORY_RATES, type OvertimeCapStatus } from '../payroll/statutory';

const round2 = (value: number) => Math.round((value + Number.EPSILON) * 100) / 100;

/* ───────────────────────────── payroll ───────────────────────────── */

export interface EpfResult {
  wagesConsidered: number; employee: number; employerEpf: number; employerEps: number;
  /** The employer's 12 %: provident fund (3.67 %) + pension (8.33 %). */
  employerTotal: number;
  /** EDLI (employees' deposit-linked insurance) and the administrative charges, which the employer pays on top of the 12 %. */
  employerEdli: number; employerAdmin: number;
  /** Everything the employer pays: the 12 %, EDLI and the administrative charges. */
  employerCost: number;
}

/**
 * Employee 12 %; employer 12 % split 8.33 % pension (EPS, on at most the ceiling) and the rest provident fund; on top of that the employer pays EDLI and the
 * administrative charges (0.5 % each, the platform's payroll rates). Each amount is rounded to the nearest rupee, as the EPFO challan is.
 */
export function epf(wages: number, options: { ceiling?: number; onActualWage?: boolean; rate?: number; edliRate?: number; adminRate?: number } = {}): EpfResult {
  const ceiling = options.ceiling ?? 15000;
  const rate = options.rate ?? 12;
  const considered = options.onActualWage ? wages : Math.min(wages, ceiling);
  const employee = Math.round((considered * rate) / 100);
  const eps = Math.round((Math.min(wages, ceiling) * 8.33) / 100);
  const employerEpf = Math.max(0, Math.round((considered * rate) / 100) - eps);
  const employerEdli = Math.round((Math.min(wages, ceiling) * (options.edliRate ?? STATUTORY_RATES.pf.edliPercent)) / 100);
  const employerAdmin = Math.round((considered * (options.adminRate ?? STATUTORY_RATES.pf.adminPercent)) / 100);
  const employerTotal = employerEpf + eps;
  return { wagesConsidered: considered, employee, employerEpf, employerEps: eps, employerTotal, employerEdli, employerAdmin, employerCost: employerTotal + employerEdli + employerAdmin };
}

export interface EsiResult { covered: boolean; employee: number; employer: number; total: number }

/** The ESI wage ceiling: 21,000 a month, 25,000 for a person with a disability. */
export const esiCeilingFor = (disability: boolean) => (disability ? STATUTORY_RATES.esi.disabilityCeiling : STATUTORY_RATES.esi.ceiling);

export interface CodeWages { total: number; counted: number; excluded: number; addBack: number; wages: number }

/**
 * Wages as the Code on Social Security, 2020 defines them (s. 2(88)), the base of ESI: basic pay, dearness allowance, retaining allowance and the other
 * fixed allowances count; house rent allowance, conveyance, overtime, commission, bonus and the employer's provident fund share do not. When those excluded
 * payments are more than half of the total pay, the part above half is added back, so that no one can take wages out of the base by renaming them.
 */
export function codeWages(input: { basicDa: number; otherFixed?: number; excluded?: number }): CodeWages {
  const basicDa = Math.max(0, input.basicDa || 0);
  const otherFixed = Math.max(0, input.otherFixed || 0);
  const excluded = Math.max(0, input.excluded || 0);
  const total = basicDa + otherFixed + excluded;
  const addBack = Math.max(0, excluded - total / 2);
  return { total: round2(total), counted: round2(basicDa + otherFixed), excluded: round2(excluded), addBack: round2(addBack), wages: round2(basicDa + otherFixed + addBack) };
}

/** ESI applies up to a wage ceiling; each contribution is rounded up to the next rupee. */
export function esi(gross: number, options: { ceiling?: number; employeeRate?: number; employerRate?: number } = {}): EsiResult {
  const ceiling = options.ceiling ?? 21000;
  if (!(gross > 0) || gross > ceiling) return { covered: false, employee: 0, employer: 0, total: 0 };
  const employee = Math.ceil(((gross * (options.employeeRate ?? 0.75)) / 100) - 1e-9);
  const employer = Math.ceil(((gross * (options.employerRate ?? 3.25)) / 100) - 1e-9);
  return { covered: true, employee, employer, total: employee + employer };
}

export interface GratuityResult { eligible: boolean; yearsCounted: number; amount: number; capped: boolean; formula: string }

/** Last drawn basic + DA x 15 / 26 x completed years, a part of a year above six months counting as a full year, up to the statutory cap. */
export function gratuity(lastDrawn: number, years: number, months: number, options: { cap?: number; minYears?: number } = {}): GratuityResult {
  const cap = options.cap ?? 2000000;
  const minYears = options.minYears ?? 5;
  const counted = years + (months > 6 ? 1 : 0);
  const eligible = years + months / 12 >= minYears - 1e-9 && counted >= minYears;
  const raw = Math.round((lastDrawn * 15 * counted) / 26);
  const amount = eligible ? Math.min(raw, cap) : 0;
  return { eligible, yearsCounted: counted, amount, capped: eligible && raw > cap, formula: `${lastDrawn} x 15 / 26 x ${counted}` };
}

export interface BonusResult { wageUsed: number; annual: number; payable: number }

/** Bonus is worked on the monthly wage up to a calculation ceiling (or the minimum wage, if higher), at 8.33 % to 20 %, for the months worked. */
export function bonus(monthlyWage: number, monthsWorked: number, options: { ceiling?: number; percent?: number } = {}): BonusResult {
  const wageUsed = Math.min(monthlyWage, options.ceiling ?? 7000);
  const percent = Math.min(20, Math.max(8.33, options.percent ?? 8.33));
  const annual = round2(wageUsed * 12 * (percent / 100));
  return { wageUsed, annual, payable: round2((annual * Math.min(12, Math.max(0, monthsWorked))) / 12) };
}

/** Overtime at the given multiple (double wages by default) of the hourly rate: monthly wage / working days / shift hours. */
export function overtime(monthlyWage: number, hours: number, options: { workingDays?: number; shiftHours?: number; multiple?: number } = {}): { hourly: number; rate: number; amount: number } {
  const hourly = monthlyWage / (options.workingDays ?? 26) / (options.shiftHours ?? 8);
  const rate = hourly * (options.multiple ?? 2);
  return { hourly: round2(hourly), rate: round2(rate), amount: round2(rate * hours) };
}

export interface DailyRatedOvertime { hourly: number; overtimeHours: number; rate: number; amount: number; dayTotal: number }

/** A daily-rated worker's normal day is 8 hours: every hour over it is overtime, at twice the ordinary hourly rate (daily wage / normal hours). */
export function overtimeDailyRated(dailyWage: number, hoursWorked: number, options: { normalHours?: number; multiple?: number } = {}): DailyRatedOvertime {
  const normal = options.normalHours && options.normalHours > 0 ? options.normalHours : STATUTORY_RATES.overtime.hoursPerDay;
  const hourly = dailyWage / normal;
  const overtimeHours = Math.max(0, hoursWorked - normal);
  const rate = hourly * (options.multiple ?? STATUTORY_RATES.overtime.multiplier);
  const amount = rate * overtimeHours;
  return { hourly: round2(hourly), overtimeHours: round2(overtimeHours), rate: round2(rate), amount: round2(amount), dayTotal: round2(dailyWage + amount) };
}

/** The normal week is 48 hours: the hours worked beyond it in a week are overtime (for a worker who is not daily-rated). */
export const overtimeHoursInWeek = (hoursWorked: number, weeklyLimit: number = STATUTORY_RATES.overtime.weeklyHours) => round2(Math.max(0, hoursWorked - weeklyLimit));

export interface OvertimeQuarter { months: number[]; total: number; cap: number; remaining: number; over: number; status: OvertimeCapStatus }

/** Overtime is limited to 144 hours in a calendar quarter (a state may set less): the three months added up and set against the cap. */
export function overtimeQuarter(monthHours: number[], cap: number = STATUTORY_RATES.overtime.quarterlyCapHours): OvertimeQuarter {
  const months = monthHours.map((hours) => Math.max(0, Number.isFinite(hours) ? hours : 0));
  const status = overtimeCapStatus(months.reduce((sum, hours) => sum + hours, 0), cap);
  return { months, total: status.hours, cap, remaining: status.remaining, over: status.over, status: status.status };
}

/* ───────────────────────────── safety ───────────────────────────── */

export interface SafetyRates { manHours: number; frequencyRate: number; severityRate: number; incidenceRate: number; averageDaysLost: number }

/** Frequency rate = injuries per million man-hours; severity rate = days lost per million man-hours; incidence rate = injuries per 1,000 employees. */
export function safetyRates(input: { injuries: number; daysLost: number; manHours: number; averageEmployees: number }): SafetyRates {
  const { injuries, daysLost, manHours, averageEmployees } = input;
  return {
    manHours,
    frequencyRate: manHours > 0 ? round2((injuries * 1000000) / manHours) : 0,
    severityRate: manHours > 0 ? round2((daysLost * 1000000) / manHours) : 0,
    incidenceRate: averageEmployees > 0 ? round2((injuries * 1000) / averageEmployees) : 0,
    averageDaysLost: injuries > 0 ? round2(daysLost / injuries) : 0,
  };
}

export const manHours = (employees: number, hoursPerDay: number, daysWorked: number) => Math.round(employees * hoursPerDay * daysWorked);

/** Risk score from a likelihood and a consequence, each 1 to 5, banded the way the platform's risk registers band it. */
export function riskScore(likelihood: number, consequence: number): { score: number; level: 'Low' | 'Medium' | 'High' | 'Extreme' } {
  const score = Math.max(1, Math.min(5, likelihood)) * Math.max(1, Math.min(5, consequence));
  return { score, level: score <= 4 ? 'Low' : score <= 9 ? 'Medium' : score <= 16 ? 'High' : 'Extreme' };
}

/* ─────────── the safety officer's chart ("Safety Calculations as Safety Officer", client's file, 2026-11-14) ───────────
 * The 15 calculations as the chart prints them, each with the chart's own example in scripts/test-calculators.ts. The chart's multipliers are used as printed
 * (LTIFR and AFR per 1,000,000 man-hours, TRIR and the incident rate per 200,000), so a result can be checked against the chart line by line. */

const rate = (count: number, base: number, per: number) => (base > 0 ? round2((count * per) / base) : 0);

/** LTIFR = lost-time injuries x 1,000,000 / total man-hours worked. */
export const ltifr = (lostTimeInjuries: number, hoursWorked: number) => rate(lostTimeInjuries, hoursWorked, 1000000);
/** TRIR = recordable cases x 200,000 / total man-hours worked. */
export const trir = (recordableCases: number, hoursWorked: number) => rate(recordableCases, hoursWorked, 200000);
/** AFR = total accidents x 1,000,000 / total man-hours worked. */
export const afr = (accidents: number, hoursWorked: number) => rate(accidents, hoursWorked, 1000000);
/** ASR = lost workdays x 1,000,000 / total man-hours worked. */
export const asr = (lostWorkdays: number, hoursWorked: number) => rate(lostWorkdays, hoursWorked, 1000000);
/** Incident rate = incidents x 200,000 / total employees worked, as the chart prints it. */
export const incidentRate = (incidents: number, employees: number) => rate(incidents, employees, 200000);

/** One ABC extinguisher (6 kg) covers about 200 - 250 square metres, "as per risk assessment and applicable standards": the fewest and the most to plan for. */
export function extinguishersFor(areaSqm: number): { fewest: number; most: number } {
  if (!(areaSqm > 0)) return { fewest: 0, most: 0 };
  return { fewest: Math.ceil(areaSqm / 250), most: Math.ceil(areaSqm / 200) };
}

/** The chart's table of permissible exposure: 85 dB 8 hours, 88 dB 4, 91 dB 2, 94 dB 1 (halved for every 3 dB). */
export const NOISE_TABLE: { level: number; hours: number }[] = [{ level: 85, hours: 8 }, { level: 88, hours: 4 }, { level: 91, hours: 2 }, { level: 94, hours: 1 }];
export const permissibleNoiseHours = (level: number) => round2(8 / Math.pow(2, (level - 85) / 3));

/** Safe oxygen in a confined space is 19.5 % - 23.5 %: below is oxygen deficient, above is a fire risk. */
export function oxygenStatus(percent: number): 'Oxygen deficient' | 'Safe' | 'Fire risk' {
  return percent < 19.5 ? 'Oxygen deficient' : percent > 23.5 ? 'Fire risk' : 'Safe';
}

/** Where a gas reading sits against its explosive limits; hot work needs the gas level below 10 % of the LEL before a permit is issued. */
export function flammability(readingPercent: number, lel: number, uel: number): { zone: 'Below LEL - too lean' | 'LEL to UEL - flammable range' | 'Above UEL - too rich'; percentOfLel: number; hotWorkAllowed: boolean } {
  const zone = readingPercent < lel ? 'Below LEL - too lean' : readingPercent > uel ? 'Above UEL - too rich' : 'LEL to UEL - flammable range';
  const percentOfLel = lel > 0 ? round2((readingPercent / lel) * 100) : 0;
  return { zone, percentOfLel, hotWorkAllowed: percentOfLel < 10 };
}

/** Scaffold load = dead load + live load + wind load (kg), and the same in tonnes. */
export const scaffoldLoad = (dead: number, live: number, wind: number) => ({ kg: round2(dead + live + wind), tonnes: round2((dead + live + wind) / 1000) });
/** Electrical power P = V x I (watts), and in kilowatts. */
export const electricalPower = (volts: number, amps: number) => ({ watts: round2(volts * amps), kilowatts: round2((volts * amps) / 1000) });
/** Pressure P = F / A in pascals (N per square metre). */
export const pressure = (forceN: number, areaSqm: number) => (areaSqm > 0 ? round2(forceN / areaSqm) : 0);
/** Safe working load SWL = breaking load / factor of safety. */
export const safeWorkingLoad = (breakingLoad: number, factorOfSafety: number) => (factorOfSafety > 0 ? round2(breakingLoad / factorOfSafety) : 0);

/** The 5 x 5 matrix of the chart: risk score = likelihood x severity, with the colour band of each square (likelihood 5 at the top, 1 at the bottom). */
export function riskMatrix(): { likelihood: number; cells: { severity: number; score: number; level: 'Low' | 'Medium' | 'High' | 'Extreme' }[] }[] {
  return [5, 4, 3, 2, 1].map((likelihood) => ({ likelihood, cells: [1, 2, 3, 4, 5].map((severity) => ({ severity, ...riskScore(likelihood, severity) })) }));
}

/* ───────────────────────────── environment ───────────────────────────── */

export interface EmissionLine { label: string; quantity: number; factor: number; kg: number }

/** Emissions are quantity x emission factor. The factors are inputs: use the current published factor for your grid and fuel. */
export function emissions(lines: { label: string; quantity: number; factor: number }[]): { lines: EmissionLine[]; totalKg: number; totalTonnes: number } {
  const done = lines.map((line) => ({ ...line, kg: round2(line.quantity * line.factor) }));
  const totalKg = round2(done.reduce((sum, line) => sum + line.kg, 0));
  return { lines: done, totalKg, totalTonnes: round2(totalKg / 1000) };
}

/** Pollutant load in kilograms a day from a flow in kilolitres a day and a concentration in mg/l (1 KLD = 1,000 l, 1,000,000 mg = 1 kg). */
export const pollutantLoadKgPerDay = (flowKld: number, concentrationMgPerL: number) => round2((flowKld * concentrationMgPerL) / 1000);

export interface WaterBalance { intensity: number; recycledShare: number; freshWater: number; lossOrUnaccounted: number }

/** Water per unit of output, the recycled share and what is not accounted for (freshwater in, less wastewater out, less recycled). */
export function waterBalance(input: { freshKld: number; recycledKld: number; dischargedKld: number; unitsPerDay: number }): WaterBalance {
  const total = input.freshKld + input.recycledKld;
  return {
    intensity: input.unitsPerDay > 0 ? round2(total / input.unitsPerDay) : 0,
    recycledShare: total > 0 ? round2((input.recycledKld / total) * 100) : 0,
    freshWater: input.freshKld,
    lossOrUnaccounted: round2(total - input.dischargedKld),
  };
}
