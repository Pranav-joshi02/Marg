import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import type { ComponentProps } from 'react'
import { cn } from '@/lib/utils'

const button = cva('btn', { variants: { variant: { primary: 'btn-primary', outline: 'btn-outline', ghost: 'btn-ghost' } }, defaultVariants: { variant: 'outline' } })

export function Button({ className, variant, asChild, ...props }: ComponentProps<'button'> & VariantProps<typeof button> & { asChild?: boolean }) {
  const Component = asChild ? Slot : 'button'
  return <Component className={cn(button({ variant }), className)} {...props} />
}
