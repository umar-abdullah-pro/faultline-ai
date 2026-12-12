import { validateAmount } from './validator.js'

export function processPayment(order) {
  // Intentional bug: accesses order.payment.amount before verifying order.payment exists
  const amount = order.payment.amount
  if (!validateAmount(amount)) {
    throw new Error('Invalid payment amount')
  }
  return { status: 'paid', amount }
}
