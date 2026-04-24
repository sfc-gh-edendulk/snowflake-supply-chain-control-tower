"use client";

import { useEffect, useState, useRef, useCallback } from "react";
import ReactMarkdown from "react-markdown";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import {
  TrendingUp,
  TrendingDown,
  AlertTriangle,
  Package,
  Store,
  Truck,
  Activity,
  Send,
  Bot,
  User,
  RefreshCw,
  Gem,
} from "lucide-react";
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Area,
  AreaChart,
} from "recharts";

interface DashboardData {
  kpi: Record<string, number>;
  margin: Record<string, unknown>[];
  stockRisk: Record<string, unknown>[];
  suppliers: Record<string, unknown>[];
  reallocation: Record<string, unknown>[];
}

interface GoldPrice {
  price: number;
  timestamp: number;
}

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

function formatEur(val: number): string {
  return new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(val);
}

function formatNumber(val: number): string {
  return new Intl.NumberFormat("fr-FR").format(val);
}

function KpiCard({
  title,
  value,
  icon: Icon,
  trend,
  alert,
}: {
  title: string;
  value: string;
  icon: React.ElementType;
  trend?: string;
  alert?: boolean;
}) {
  return (
    <Card className={`relative overflow-hidden ${alert ? "border-amber-500/50" : "border-border/50"}`}>
      <CardContent className="p-4">
        <div className="flex items-center justify-between">
          <div className="space-y-1">
            <p className="text-xs text-muted-foreground uppercase tracking-wider">{title}</p>
            <p className="text-2xl font-bold tracking-tight">{value}</p>
            {trend && (
              <p className={`text-xs flex items-center gap-1 ${trend.startsWith("+") ? "text-emerald-500" : "text-rose-500"}`}>
                {trend.startsWith("+") ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
                {trend}
              </p>
            )}
          </div>
          <div className={`p-2 rounded-lg ${alert ? "bg-amber-500/10 text-amber-500" : "bg-primary/10 text-primary"}`}>
            <Icon className="h-5 w-5" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function GoldPriceTicker({ livePrice, dbPrice }: { livePrice: GoldPrice | null; dbPrice: number }) {
  const price = livePrice?.price || dbPrice;
  const diff = livePrice ? livePrice.price - dbPrice : 0;
  const pct = dbPrice ? ((diff / dbPrice) * 100).toFixed(2) : "0";

  return (
    <div className="flex items-center gap-3 px-4 py-2 rounded-lg bg-amber-500/10 border border-amber-500/30">
      <div className="h-2 w-2 rounded-full bg-amber-500 animate-pulse" />
      <span className="text-xs text-muted-foreground uppercase tracking-wider">Or LIVE</span>
      <span className="text-lg font-bold text-amber-500">{formatEur(price)}/oz</span>
      {diff !== 0 && (
        <Badge variant={diff > 0 ? "destructive" : "secondary"} className="text-xs">
          {diff > 0 ? "+" : ""}{pct}%
        </Badge>
      )}
    </div>
  );
}

function extractAgentText(response: Record<string, unknown>): string {
  try {
    if (response.message) return response.message as string;
    if (response.choices && Array.isArray(response.choices)) {
      const choice = response.choices[0] as Record<string, unknown>;
      if (choice?.messages && Array.isArray(choice.messages)) {
        const texts: string[] = [];
        for (const msg of choice.messages) {
          const m = msg as Record<string, unknown>;
          if (m.type === "text" && m.content) {
            texts.push(m.content as string);
          }
        }
        if (texts.length) return texts.join("\n\n");
      }
    }
    return JSON.stringify(response, null, 2);
  } catch {
    return String(response);
  }
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [liveGold, setLiveGold] = useState<GoldPrice | null>(null);
  const [loading, setLoading] = useState(true);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const fetchDashboard = useCallback(async () => {
    try {
      const res = await fetch("/api/dashboard");
      const json = await res.json();
      setData(json);
    } catch (err) {
      console.error("Failed to load dashboard:", err);
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchGoldPrice = useCallback(async () => {
    try {
      const res = await fetch("/api/gold-price");
      const json = await res.json();
      if (json.price) setLiveGold(json);
    } catch {
      // silently fail
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
    fetchGoldPrice();
    const interval = setInterval(fetchGoldPrice, 300000);
    return () => clearInterval(interval);
  }, [fetchDashboard, fetchGoldPrice]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || chatLoading) return;

    const userMsg: ChatMessage = { role: "user", content: input.trim(), timestamp: new Date() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setChatLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg.content, conversationId }),
      });
      const json = await res.json();
      if (json.error) throw new Error(json.error);

      const text = typeof json.response === "string" ? json.response : extractAgentText(json.response);
      setMessages((prev) => [...prev, { role: "assistant", content: text, timestamp: new Date() }]);
      if (json.conversationId) setConversationId(json.conversationId);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Désolé, une erreur est survenue. Veuillez réessayer.", timestamp: new Date() },
      ]);
    } finally {
      setChatLoading(false);
      inputRef.current?.focus();
    }
  };

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-4">
          <Gem className="h-12 w-12 text-amber-500 animate-pulse" />
          <p className="text-muted-foreground">Chargement du Tour de Contrôle...</p>
        </div>
      </div>
    );
  }

  const kpi = data?.kpi || {};
  const marginData = (data?.margin || []).map((d) => ({
    date: String(d.DATE).slice(5),
    gold: Number(d.GOLD_PRICE_EUR),
    margin: Number(d.AVG_PORTFOLIO_MARGIN_PCT),
    critique: Number(d.NB_PRODUITS_MARGE_CRITIQUE),
  }));
  const latestGoldDb = marginData.length ? marginData[marginData.length - 1].gold : 0;
  const latestMargin = marginData.length ? marginData[marginData.length - 1].margin : 0;
  const prevGold = marginData.length > 1 ? marginData[marginData.length - 2].gold : latestGoldDb;
  const goldChangePct = prevGold ? (((latestGoldDb - prevGold) / prevGold) * 100).toFixed(1) : "0";
  const totalRuptures = (data?.stockRisk || []).reduce(
    (a, s) => a + Number(s.NB_RUPTURES || 0) + Number(s.NB_CRITIQUES || 0),
    0
  );

  return (
    <div className="flex h-screen bg-background">
      {/* Dashboard (left ~65%) */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-amber-500/10">
              <Gem className="h-6 w-6 text-amber-500" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">Joaillerie Aurore</h1>
              <p className="text-xs text-muted-foreground">Tour de Contrôle Supply Chain</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <GoldPriceTicker livePrice={liveGold} dbPrice={latestGoldDb} />
            <button
              onClick={() => { setLoading(true); fetchDashboard(); fetchGoldPrice(); }}
              className="p-2 rounded-lg hover:bg-muted transition-colors"
            >
              <RefreshCw className="h-4 w-4 text-muted-foreground" />
            </button>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard
            title="Cours de l'Or"
            value={`${formatEur(latestGoldDb)}/oz`}
            icon={Activity}
            trend={`${Number(goldChangePct) >= 0 ? "+" : ""}${goldChangePct}%`}
          />
          <KpiCard
            title="Marge Portfolio"
            value={`${latestMargin.toFixed(1)}%`}
            icon={TrendingUp}
            alert={latestMargin < 30}
          />
          <KpiCard
            title="Alertes Stock"
            value={String(totalRuptures)}
            icon={AlertTriangle}
            alert={totalRuptures > 10}
          />
          <KpiCard
            title="CA 30j"
            value={formatEur(Number(kpi.TOTAL_CA || 0))}
            icon={Store}
          />
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Gold Price + Margin Chart */}
          <Card className="border-border/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium">Cours de l&apos;Or vs Marge</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-[220px]">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={marginData.slice(-90)}>
                    <defs>
                      <linearGradient id="goldGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.3} />
                        <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                    <YAxis yAxisId="gold" tick={{ fontSize: 10 }} stroke="#f59e0b" />
                    <YAxis yAxisId="margin" orientation="right" tick={{ fontSize: 10 }} stroke="#ef4444" />
                    <Tooltip
                      contentStyle={{
                        background: "hsl(var(--card))",
                        border: "1px solid hsl(var(--border))",
                        borderRadius: "8px",
                        fontSize: 12,
                      }}
                    />
                    <Area yAxisId="gold" type="monotone" dataKey="gold" stroke="#f59e0b" fill="url(#goldGrad)" name="Or (€/oz)" />
                    <Line yAxisId="margin" type="monotone" dataKey="margin" stroke="#ef4444" dot={false} strokeWidth={2} name="Marge (%)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>

          {/* Stock Risk by Store */}
          <Card className="border-border/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium">Risque Rupture par Magasin</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="h-[220px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={(data?.stockRisk || []).slice(0, 10)} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
                    <XAxis type="number" tick={{ fontSize: 10 }} stroke="hsl(var(--muted-foreground))" />
                    <YAxis dataKey="STORE_NAME" type="category" tick={{ fontSize: 9 }} width={100} stroke="hsl(var(--muted-foreground))" />
                    <Tooltip
                      contentStyle={{
                        background: "hsl(var(--card))",
                        border: "1px solid hsl(var(--border))",
                        borderRadius: "8px",
                        fontSize: 12,
                      }}
                    />
                    <Bar dataKey="TAUX_RUPTURE_PCT" fill="#ef4444" radius={[0, 4, 4, 0]} name="Taux rupture %" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Bottom Tables Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Supplier Performance */}
          <Card className="border-border/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium flex items-center gap-2">
                <Truck className="h-4 w-4" />
                Performance Fournisseurs
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border/50">
                      <th className="text-left py-2 font-medium text-muted-foreground">Fournisseur</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">À l&apos;heure</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">Retard moy.</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">Alertes</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data?.suppliers || []).map((s, i) => (
                      <tr key={i} className="border-b border-border/30">
                        <td className="py-1.5 font-medium">{String(s.SUPPLIER_NAME)}</td>
                        <td className="py-1.5 text-right">
                          <Badge variant={Number(s.ON_TIME_PCT) > 80 ? "secondary" : "destructive"} className="text-[10px]">
                            {Number(s.ON_TIME_PCT).toFixed(0)}%
                          </Badge>
                        </td>
                        <td className="py-1.5 text-right text-muted-foreground">{Number(s.AVG_DELAY_DAYS).toFixed(1)}j</td>
                        <td className="py-1.5 text-right text-rose-500 font-medium">{String(s.NB_ALERTES_CRITIQUES)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          {/* Inventory Reallocation */}
          <Card className="border-border/50">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm font-medium flex items-center gap-2">
                <Package className="h-4 w-4" />
                Réallocation Inventaire
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border/50">
                      <th className="text-left py-2 font-medium text-muted-foreground">Magasin</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">Valeur à risque</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">Transférable</th>
                      <th className="text-right py-2 font-medium text-muted-foreground">Échéance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(data?.reallocation || []).slice(0, 8).map((r, i) => (
                      <tr key={i} className="border-b border-border/30">
                        <td className="py-1.5 font-medium">{String(r.STORE_NAME)}</td>
                        <td className="py-1.5 text-right text-rose-500">{formatEur(Number(r.VALUE_AT_RISK_EUR))}</td>
                        <td className="py-1.5 text-right text-emerald-500">{formatEur(Number(r.TOTAL_TRANSFERABLE_VALUE_EUR))}</td>
                        <td className="py-1.5 text-right text-muted-foreground text-[10px]">
                          {r.EARLIEST_REALLOCATION_DATE ? String(r.EARLIEST_REALLOCATION_DATE).slice(0, 10) : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Chatbot (right panel) */}
      <div className="w-[400px] border-l border-border/50 flex flex-col bg-card/50">
        {/* Chat Header */}
        <div className="p-4 border-b border-border/50">
          <div className="flex items-center gap-2">
            <div className="p-1.5 rounded-lg bg-amber-500/10">
              <Bot className="h-4 w-4 text-amber-500" />
            </div>
            <div>
              <h2 className="text-sm font-semibold">Assistant IA</h2>
              <p className="text-[10px] text-muted-foreground">Cortex Agent · FR / EN</p>
            </div>
          </div>
        </div>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center space-y-4">
              <Bot className="h-12 w-12 text-muted-foreground/30" />
              <div className="space-y-2">
                <p className="text-sm text-muted-foreground">Posez vos questions sur la supply chain</p>
                <div className="flex flex-col gap-2">
                  {[
                    "Quels magasins ont le plus de ruptures ?",
                    "Combien de stock est immobilisé par magasin ?",
                    "Quel est l'impact de l'or sur les marges ?",
                  ].map((q, i) => (
                    <button
                      key={i}
                      onClick={() => { setInput(q); }}
                      className="text-xs text-left px-3 py-2 rounded-lg bg-muted/50 hover:bg-muted transition-colors text-muted-foreground"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`flex gap-2 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              {msg.role === "assistant" && (
                <div className="p-1 rounded-full bg-amber-500/10 h-6 w-6 flex items-center justify-center flex-shrink-0 mt-1">
                  <Bot className="h-3 w-3 text-amber-500" />
                </div>
              )}
              <div
                className={`max-w-[85%] rounded-xl px-3 py-2 text-sm ${
                  msg.role === "user"
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted/50 text-foreground"
                }`}
              >
                  {msg.role === "assistant" ? (
                  <div className="prose prose-sm prose-invert max-w-none [&_ul]:list-disc [&_ul]:pl-4 [&_ol]:list-decimal [&_ol]:pl-4 [&_li]:my-0.5 [&_p]:my-1 [&_strong]:text-amber-400 [&_h1]:text-base [&_h2]:text-sm [&_h3]:text-sm [&_h1]:font-bold [&_h2]:font-bold [&_h3]:font-semibold [&_h1]:mt-2 [&_h2]:mt-2 [&_h3]:mt-1 [&_code]:bg-muted [&_code]:px-1 [&_code]:rounded [&_code]:text-xs leading-relaxed">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                ) : (
                  <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                )}
              </div>
              {msg.role === "user" && (
                <div className="p-1 rounded-full bg-primary/10 h-6 w-6 flex items-center justify-center flex-shrink-0 mt-1">
                  <User className="h-3 w-3" />
                </div>
              )}
            </div>
          ))}

          {chatLoading && (
            <div className="flex gap-2">
              <div className="p-1 rounded-full bg-amber-500/10 h-6 w-6 flex items-center justify-center flex-shrink-0">
                <Bot className="h-3 w-3 text-amber-500 animate-pulse" />
              </div>
              <div className="bg-muted/50 rounded-xl px-3 py-2">
                <div className="flex gap-1">
                  <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce" style={{ animationDelay: "0ms" }} />
                  <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce" style={{ animationDelay: "150ms" }} />
                  <span className="h-2 w-2 rounded-full bg-muted-foreground/50 animate-bounce" style={{ animationDelay: "300ms" }} />
                </div>
              </div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        <Separator />

        {/* Chat Input */}
        <div className="p-4">
          <div className="flex gap-2">
            <input
              ref={inputRef}
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") sendMessage(); }}
              placeholder="Posez une question..."
              className="flex-1 rounded-lg border border-border/50 bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-amber-500/50"
              disabled={chatLoading}
            />
            <button
              onClick={sendMessage}
              disabled={chatLoading || !input.trim()}
              className="p-2 rounded-lg bg-amber-500 text-white hover:bg-amber-600 transition-colors disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
