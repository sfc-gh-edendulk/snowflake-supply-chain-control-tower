import { NextResponse } from "next/server";

const API_KEY = process.env.METAL_PRICE_API_KEY || "";

export async function GET() {
  try {
    const res = await fetch(
      `https://api.metalpriceapi.com/v1/latest?api_key=${API_KEY}&base=EUR&currencies=XAU`,
      { next: { revalidate: 300 } }
    );

    if (!res.ok) {
      return NextResponse.json({ error: "API request failed" }, { status: 502 });
    }

    const data = await res.json();

    if (!data.success || !data.rates?.EURXAU) {
      return NextResponse.json({ error: "Invalid API response" }, { status: 502 });
    }

    const eurPerOz = 1 / data.rates.EURXAU;

    return NextResponse.json({
      price: Math.round(eurPerOz * 100) / 100,
      currency: "EUR",
      unit: "oz",
      timestamp: data.timestamp,
    });
  } catch (error) {
    console.error("Gold price error:", error);
    return NextResponse.json({ error: "Failed to fetch gold price" }, { status: 500 });
  }
}
