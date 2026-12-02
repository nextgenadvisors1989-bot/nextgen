/**
 * The notes that go with the Overtime and ESI calculators: the structure (limits, rates, who is covered, when it starts), the worked examples and the checklist.
 *
 * The content summarises two published guides (Kredily, "Overtime Pay in India 2026"; HRTailor, "ESIC wage ceiling 2026: employer guide"), which in turn summarise the
 * Occupational Safety, Health and Working Conditions Code, 2020, the Code on Wages, 2019, the Code on Social Security, 2020 and their Central Rules. It is not the text of
 * those laws: every page that shows it says so, names the guides, and tells the reader that a state may differ. The worked figures are checked against the calculators in
 * scripts/test-calculators.ts, so the examples on the page and the calculators cannot drift apart.
 */
export interface GuideSection { heading: string; points: string[] }
export interface GuideExample { title: string; lines: string[] }
export interface Guide {
  id: string;
  title: string;
  intro: string;
  atAGlance: [string, string][];
  sections: GuideSection[];
  examples: GuideExample[];
  checklistTitle: string;
  checklist: string[];
  note: string;
  sources: { label: string; url: string }[];
}

export const OVERTIME_GUIDE: Guide = {
  id: 'overtime-structure',
  title: 'Overtime structure under the Labour Codes',
  intro: 'How many hours are normal, when overtime starts, what it is paid at and how many overtime hours a worker can be given in a quarter.',
  atAGlance: [
    ['Weekly limit', '48 hours'],
    ['Daily limit', '8 hours for a daily-rated worker; state rules may allow 9 for others'],
    ['Spread-over', 'Up to 12 hours a day, rest breaks included'],
    ['Rest break', 'At least 30 minutes after 5 hours of continuous work'],
    ['Weekly rest', 'One day off every week'],
    ['Overtime rate', 'At least twice the ordinary rate of wages'],
    ['Overtime cap', '144 hours in a calendar quarter, with the worker\'s consent'],
    ['Main laws', 'Occupational Safety, Health and Working Conditions Code, 2020 (hours) and Code on Wages, 2019 (pay)'],
  ],
  sections: [
    {
      heading: 'Who the overtime rules cover',
      points: [
        'The limits and the overtime pay apply to workers: factory and warehouse staff, store staff, drivers, support agents, technicians.',
        'People employed mainly in a managerial or administrative role, and supervisors whose wages are above the Code\'s threshold, are generally outside them.',
        'The job title does not decide it; the duties and the pay do.',
      ],
    },
    {
      heading: 'When overtime starts',
      points: [
        'A daily-rated worker: every hour over 8 in a day.',
        'Everyone else: generally every hour over 48 in a week, or beyond the daily hours the state rules set, whichever applies.',
        'Two conditions for every overtime hour: the worker agrees (overtime cannot be forced; keep the consent on file) and the quarter\'s total stays within 144 hours. A state may set a lower cap.',
      ],
    },
    {
      heading: 'How overtime is paid',
      points: [
        'The ordinary rate of wages is basic plus dearness allowance. Where other allowances are more than half of the total pay, the excess is added back (the 50 % rule).',
        'Hourly rate = monthly wages / 26 days / 8 hours. Overtime is paid at twice that, for the hours worked, with the wages of the same wage period.',
        'Overtime is fully taxable as salary, is generally left out of provident fund wages, and the ordinary rate can never be below the minimum wage.',
        'Show the overtime hours on the muster roll, the overtime pay in the salary register and both on the wage slip.',
      ],
    },
    {
      heading: 'Weekly offs, holidays and night shifts',
      points: [
        'Work on a weekly off earns overtime pay for that day and a substitute day of rest (narrow exceptions apply). A comp-off alone does not replace the double-rate payment for a covered worker.',
        'Women may work night shifts (broadly before 6 am and after 7 pm) only with their consent and with the safety measures the Central Rules require, such as safe transport and workplace security. The normal overtime rules apply to those shifts too.',
      ],
    },
  ],
  examples: [
    {
      title: 'A monthly-paid worker',
      lines: [
        'Basic + DA Rs 26,000 a month, 10 hours of overtime in October.',
        'Daily rate: 26,000 / 26 = Rs 1,000. Ordinary hourly rate: 1,000 / 8 = Rs 125.',
        'Overtime rate: 125 x 2 = Rs 250 an hour. Overtime pay: 250 x 10 = Rs 2,500.',
        'HRA and other allowances do not enter the calculation unless the 50 % rule adds them back.',
      ],
    },
    {
      title: 'A daily-rated worker',
      lines: [
        'Rs 800 a day for an 8-hour day; the worker puts in 11 hours one day.',
        'Ordinary hourly rate: 800 / 8 = Rs 100. Overtime hours: 11 - 8 = 3.',
        'Overtime pay: 100 x 2 x 3 = Rs 600. Pay for the day: 800 + 600 = Rs 1,400.',
      ],
    },
    {
      title: 'A shop on a 9-hour day',
      lines: [
        'State rules may allow a 9-hour day, but the 48-hour week still applies.',
        'Six days of 9 hours is 54 hours: 6 hours of overtime that week.',
      ],
    },
    {
      title: 'Tracking the 144-hour cap',
      lines: [
        'Worker A: 40 + 48 + 50 = 138 hours, 6 hours left.',
        'Worker B: 30 + 35 + 52 = 117 hours, within the cap.',
        'Worker C: 55 + 50 + 45 = 150 hours, 6 hours over the cap. No single month looked extreme, but the quarter did: check the running total every week and stop scheduling overtime near 144.',
      ],
    },
  ],
  checklistTitle: 'Overtime compliance checklist',
  checklist: [
    'Fix the normal hours and the spread-over for each shift, within the state rules.',
    'Record the actual hours every day, overtime included.',
    'Get the worker\'s consent before overtime and keep it on file.',
    'Track overtime by quarter against 144 hours, or the state limit.',
    'Pay at twice the ordinary rate, on basic plus DA with the 50 % rule.',
    'Pay overtime with the same wage period\'s wages.',
    'Show overtime hours and overtime pay on the wage slip.',
  ],
  note: 'This is a summary of the two Codes and their Central Rules as set out in the guides listed below, not the text of the law. State rules differ (some states set a shorter spread-over or a lower quarterly cap) and were still being finalised in several states. Check the notified text for your state before you rely on it; it is general information, not legal advice.',
  sources: [
    { label: 'Kredily: Overtime Pay in India 2026, rules, formula and examples', url: 'https://kredily.com/overtime-pay-working-hours-india/' },
  ],
};

export const ESI_GUIDE: Guide = {
  id: 'esi-structure',
  title: 'ESI wage ceiling and contribution',
  intro: 'Who is covered, the wage ceiling, what counts as wages, the two shares and when the money is due.',
  atAGlance: [
    ['Wage ceiling', 'Rs 21,000 a month'],
    ['Person with a disability', 'Rs 25,000 a month'],
    ['Employee share', '0.75 % of wages'],
    ['Employer share', '3.25 % of wages (4 % in all), each share rounded up to the next rupee'],
    ['Due date', 'By the 15th of the following month, both shares on one challan'],
    ['Coverage', 'Most establishments with 10 or more employees (some states set a lower number); from the date of joining, with no probation'],
  ],
  sections: [
    {
      heading: 'The ceiling: Rs 21,000, not Rs 30,000',
      points: [
        'The ceiling is Rs 21,000 a month in wages, and Rs 25,000 for a person with a disability.',
        'A rise to Rs 30,000 has been discussed, but no notification had been issued when the reference guide below last checked (19 October 2026). The Central Government can change the ceiling by notification under the Code on Social Security, 2020, so check the current figure before you stop or start contributions.',
      ],
    },
    {
      heading: 'What counts as wages',
      points: [
        'ESI is worked on wages as the Code on Social Security defines them, not on gross pay.',
        'Counted: basic pay, dearness allowance, retaining allowance and the other fixed allowances.',
        'Not counted: house rent allowance, conveyance, overtime, commission, bonus and the employer\'s provident fund share.',
        'The 50 % rule: when the payments that are not counted are more than half of the total pay, the part above half is added back to wages.',
      ],
    },
    {
      heading: 'Contribution periods and the ceiling',
      points: [
        'There are two contribution periods in a year: 1 April to 30 September and 1 October to 31 March.',
        'An employee whose wages go above the ceiling during a period stays covered until that period ends, and leaves ESI from the start of the next period. Coverage does not stop in the middle of a period after an increment.',
      ],
    },
    {
      heading: 'Late payment',
      points: [
        'Simple interest for every day of delay at the rate notified under the Code, and damages of 1 % of the arrears for each month of delay, up to the amount of the contribution, after notice and a hearing.',
        'Non-payment can also lead to prosecution under the Code; where the employee\'s share was deducted but not paid, the penalty is heavier.',
      ],
    },
  ],
  examples: [
    {
      title: 'Wages of Rs 18,000 (all basic + DA)',
      lines: [
        'Employee: 0.75 % of 18,000 = Rs 135. Employer: 3.25 % of 18,000 = Rs 585.',
        'Paid in all: Rs 720 a month for this employee.',
      ],
    },
    {
      title: 'Rs 30,000 of total pay, split half and half',
      lines: [
        'Basic + DA Rs 15,000 and Rs 15,000 of house rent and conveyance: the payments not counted are exactly half of the pay, so nothing is added back.',
        'Wages for ESI are Rs 15,000: inside the ESI ceiling.',
      ],
    },
    {
      title: 'Rs 30,000 of total pay, mostly basic + DA',
      lines: [
        'Basic + DA Rs 22,000 and Rs 8,000 of allowances that are not counted: wages are Rs 22,000.',
        'That is above the Rs 21,000 ceiling, so ESI does not apply to this employee from the next period.',
      ],
    },
  ],
  checklistTitle: 'ESI compliance checklist',
  checklist: [
    'Confirm that every employee whose wages are up to Rs 21,000 (Rs 25,000 for a person with a disability) is enrolled and has an insurance number.',
    'Check that contract, apprentice and fixed-term staff working on the premises are covered.',
    'Work the wages on the Code definition, adding back the excess when the payments not counted are above half of the pay.',
    'Pay the challan by the 15th of the following month.',
    'Track increments: keep an employee covered to the end of the contribution period.',
    'Give every insured person the IP card and tell them which dispensary to use.',
    'Reconcile the challan with the payroll register every month.',
    'Watch for a notification on the ceiling and update payroll within 15 days of it.',
  ],
  note: 'This is a summary of the Code on Social Security, 2020 and the ESI rules as set out in the guide listed below, not the text of the law. The ceiling, the rates and the wage definition are revised by notification: confirm them with the Employees\' State Insurance Corporation (esic.gov.in) before you rely on a figure. It is general information, not legal advice.',
  sources: [
    { label: 'HRTailor: ESIC wage ceiling 2026, employer guide', url: 'https://hrtailor.com/esic-wage-ceiling-2026-employer-guide/' },
    { label: 'Employees\' State Insurance Corporation', url: 'https://www.esic.gov.in/' },
  ],
};
