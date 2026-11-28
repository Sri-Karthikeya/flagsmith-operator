const CART_LIMIT_FLAG = "max-items";

export const cartLimit = (flags: Record<string, number>) => flags[CART_LIMIT_FLAG] ?? 5;
