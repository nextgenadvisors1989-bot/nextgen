import type { Metadata } from 'next';
import { requirePageUser } from '@/lib/auth/permission-check';
import { Calculators } from '@/components/public/calculators';

export const metadata: Metadata = { title: 'Payroll Calculators' };
export const dynamic = 'force-dynamic';

const PAYROLL = ['payroll'];

export default async function EmployeeCalculatorsPage({ searchParams }: { searchParams: Promise<{ tool?: string }> }) {
  await requirePageUser();
  const { tool } = await searchParams;
  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-xl font-semibold text-ink">Payroll Calculators</h1>
        <p className="mt-1 max-w-4xl text-sm text-ink-muted">
          Work out your own provident fund, ESI, gratuity, bonus and overtime, and check them against your payslip. Each calculator shows the formula it uses, the ceilings (PF wages up to ₹25,000; ESI wages up to ₹21,000, or ₹25,000 for a person with a disability) and the rules behind them. These are estimates: your payslip is the record of what was paid. Nothing you type here is saved.
        </p>
      </header>
      <Calculators initial={tool ?? 'epf'} groups={PAYROLL} />
    </div>
  );
}
