import flagsmith from "flagsmith";

export function renderCheckout(user) {
  if (flagsmith.hasFeature("new-checkout")) {
    return renderNewCheckout(user);
  }
  return renderOldCheckout(user);
}
