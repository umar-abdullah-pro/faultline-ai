import { cva } from 'class-variance-authority'
import { cn } from '../../lib/utils.js'

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition-colors',
  {
    variants: {
      variant: {
        default: 'border-zinc-700 bg-zinc-800 text-zinc-100',
        secondary: 'border-zinc-800 bg-zinc-900 text-zinc-300',
        outline: 'border-zinc-700 text-zinc-300',
        success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
        warning: 'border-amber-500/30 bg-amber-500/10 text-amber-200',
        destructive: 'border-red-500/30 bg-red-500/10 text-red-300',
        info: 'border-sky-500/30 bg-sky-500/10 text-sky-300',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

/**
 * shadcn/ui Badge primitive.
 * @param {{
 *   className?: string,
 *   variant?: 'default' | 'secondary' | 'outline' | 'success' | 'warning' | 'destructive' | 'info',
 *   [key: string]: any
 * }} props
 */
export function Badge({ className, variant, ...props }) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />
}
