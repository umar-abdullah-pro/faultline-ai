import { processPayment } from './payment.js'

export function handleCheckout(req) {
  const order = req.body
  return processPayment(order)
}
