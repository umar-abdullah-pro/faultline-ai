export function validateAmount(amount) {
  return typeof amount === 'number' && amount > 0
}
