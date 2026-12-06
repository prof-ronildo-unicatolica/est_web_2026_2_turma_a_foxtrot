
export function datasReservaValidas(checkin, checkout) {
  return Boolean(
    checkin &&
    checkout &&
    checkout > checkin
  )
}
