import { cva } from 'class-variance-authority'
import { cn } from '../../lib/utils.js'

const alertVariants = cva(
  'relative w-full rounded-lg border px-3.5 py-2.5 text-xs flex items-start gap-2.5',
  {
    variants: {
      variant: {
        default: 'border-zinc-800 bg-zinc-900 text-zinc-200',
        warning: 'border-amber-500/30 bg-amber-500/10 text-amber-200',
        destructive: 'border-red-500/30 bg-red-500/10 text-red-300',
        success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
)

/**
 * shadcn/ui Alert primitive.
 * @param {{
 *   className?: string,
 *   variant?: 'default' | 'warning' | 'destructive' | 'success',
 *   [key: string]: any
 * }} props
 */
export function Alert({ className, variant, ...props }) {
  return <div className={cn(alertVariants({ variant }), className)} {...props} />
}
