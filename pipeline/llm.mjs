// pipeline/llm.mjs —— 单 key 多模型路由（阿里云百炼，OpenAI 兼容协议）
//
//   import { chat } from "./llm.mjs";
//   const r = await chat({ stage: "PAPER_DRAFT", messages: [{ role: "user", content: "..." }] });
//   console.log(r.text, r.model, r.costCNY);
//
// 路由表在 config/models.json，改一行就能给某个阶段换模型。

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));

function firstExisting(candidates) {
  const resolved = candidates.map((p) => (p ? path.resolve(p) : null));
  return resolved.find((p) => p && fs.existsSync(p)) || null;
}

// 配置查找顺序：LLM_CONFIG 环境变量 → <当前工作目录>/config/models.json → <本文件>/../config/models.json
const CONFIG_PATH = firstExisting([
  process.env.LLM_CONFIG,
  path.join(process.cwd(), "config", "models.json"),
  path.join(HERE, "..", "config", "models.json"),
]);
if (!CONFIG_PATH) {
  throw new Error(
    "找不到 config/models.json。设置 LLM_CONFIG=<绝对路径>，或把 models.json 放到 <项目>/config/ 下。"
  );
}

const LOG_PATH = process.env.LLM_LOG
  ? path.resolve(process.env.LLM_LOG)
  : path.join(path.dirname(CONFIG_PATH), "..", "results", "_llm_log.jsonl");

/* ---------- env ---------- */

function loadEnv() {
  // .env 查找顺序：<当前工作目录> → <本文件目录> → <本文件>/..
  const file = firstExisting([
    path.join(process.cwd(), ".env"),
    path.join(HERE, ".env"),
    path.join(HERE, "..", ".env"),
  ]);
  if (!file) return;
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/)) {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/);
    if (!m) continue;
    const val = m[2].replace(/^["']|["']$/g, "");
    const existing = process.env[m[1]];
    if (!existing) {
      process.env[m[1]] = val;
    } else if (existing !== val) {
      // 环境里已经有一份不同的值（常见于旧的 setx / CI 变量），会静默盖掉 .env，
      // 表现为莫名其妙 401。这里显式告警，值只打印首尾几位。
      const mask = (s) => (s.length > 14 ? `${s.slice(0, 10)}…${s.slice(-4)}` : "***");
      console.warn(
        `[llm] 警告：环境变量 ${m[1]} 已存在且与 .env 不同，实际生效的是环境变量 ${mask(existing)}，.env 的 ${mask(val)} 被忽略。`
      );
    }
  }
}
loadEnv();

/* ---------- config ---------- */

export const CONFIG = JSON.parse(fs.readFileSync(CONFIG_PATH, "utf8"));

export function resolveModel(stage) {
  const model = CONFIG.routes[stage];
  if (!model) throw new Error(`未知阶段 ${stage}，可选：${Object.keys(CONFIG.routes).join(", ")}`);
  if (!CONFIG.models[model]) throw new Error(`阶段 ${stage} 指向未登记的模型 ${model}`);
  return model;
}

/* ---------- 计费 ---------- */

// 北京时间是否为忙时（工作日 9-12、14-18）
export function isPeak(date = new Date()) {
  const bj = new Date(date.getTime() + 8 * 3600 * 1000);
  const day = bj.getUTCDay(); // 0=周日
  if (day === 0 || day === 6) return false;
  const h = bj.getUTCHours();
  return CONFIG.pricing.peakHoursBeijing.some(([a, b]) => h >= a && h < b);
}

export function priceOf(modelId, usage, at = new Date()) {
  const m = CONFIG.models[modelId];
  const peak = m.inPeak != null && isPeak(at);
  const inRate = peak ? m.inPeak : m.in;
  const outRate = peak ? m.outPeak : m.out;
  const cachedIn = usage.cachedInputTokens || 0;
  const freshIn = Math.max((usage.inputTokens || 0) - cachedIn, 0);
  const out = usage.outputTokens || 0;

  let cost = (freshIn * inRate + out * outRate) / 1e6;
  if (cachedIn) cost += (cachedIn * (m.cacheHit ?? inRate)) / 1e6;
  return { costCNY: Number(cost.toFixed(6)), inRate, outRate, peak };
}

/* ---------- 调用 ---------- */

const RETRYABLE = new Set([408, 409, 429, 500, 502, 503, 504]);

export async function chat({
  stage,
  messages,
  model,
  temperature = 0.3,
  maxTokens = 8192,
  json = false,
  timeoutMs = 180000,
  retries = 3,
  meta = {},
}) {
  const apiKey = process.env[CONFIG.provider.apiKeyEnv];
  if (!apiKey) throw new Error(`缺少 ${CONFIG.provider.apiKeyEnv}，复制 .env.example 为 .env 并填入`);

  const modelId = model || resolveModel(stage);
  const baseUrl = (process.env.LLM_BASE_URL || CONFIG.provider.baseUrl).replace(/\/+$/, "");
  const body = {
    model: modelId,
    messages,
    max_tokens: maxTokens,
  };
  // Kimi k3 拒绝 temperature 参数（400 invalid_parameter_error）；其余模型保留默认 0.3
  if (!/^kimi-/i.test(modelId)) body.temperature = temperature;
  if (json) body.response_format = { type: "json_object" };

  let lastErr;
  for (let attempt = 1; attempt <= retries; attempt++) {
    const started = Date.now();
    try {
      const res = await fetch(`${baseUrl}/chat/completions`, {
        method: "POST",
        headers: {
          "content-type": "application/json",
          authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify(body),
        signal: AbortSignal.timeout(timeoutMs),
      });

      if (!res.ok) {
        const text = await res.text();
        const err = new Error(`${res.status} ${text.slice(0, 300)}`);
        err.status = res.status;
        throw err;
      }

      const data = await res.json();
      const usage = {
        inputTokens: data.usage?.prompt_tokens ?? 0,
        outputTokens: data.usage?.completion_tokens ?? 0,
        cachedInputTokens: data.usage?.prompt_tokens_details?.cached_tokens ?? 0,
      };
      const billed = priceOf(modelId, usage);

      // 思考型模型（DeepSeek / Kimi）会把过程放在 reasoning_content，
      // max_tokens 太小时正文可能是空的，只留下思维链。
      const msg = data.choices?.[0]?.message ?? {};
      const result = {
        text: msg.content ?? "",
        reasoning: msg.reasoning_content ?? null,
        onlyReasoning: !msg.content && Boolean(msg.reasoning_content),
        finishReason: data.choices?.[0]?.finish_reason ?? null,
        model: modelId,
        stage: stage || null,
        usage,
        ...billed,
        latencyMs: Date.now() - started,
        requestId: data.id ?? null,
      };

      appendLog(result, meta);
      return result;
    } catch (err) {
      lastErr = err;
      const retryable = err.status == null || RETRYABLE.has(err.status);
      if (!retryable || attempt === retries) break;
      await sleep(1000 * 2 ** (attempt - 1));
    }
  }
  throw lastErr;
}

/* ---------- 记录 ---------- */

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function appendLog(result, meta) {
  try {
    fs.mkdirSync(path.dirname(LOG_PATH), { recursive: true });
    const line = JSON.stringify({
      ts: new Date().toISOString(),
      stage: result.stage,
      model: result.model,
      requestId: result.requestId,
      usage: result.usage,
      costCNY: result.costCNY,
      peak: result.peak,
      latencyMs: result.latencyMs,
      finishReason: result.finishReason,
      ...meta,
    });
    fs.appendFileSync(LOG_PATH, line + "\n");
  } catch {
    /* 日志失败不影响主流程 */
  }
}

/* ---------- 预算小工具 ---------- */

export function estimatePaperCost(stagesPerRun = 26, avgIn = 40000, avgOut = 3000) {
  let total = 0;
  const detail = [];
  for (const [stage, model] of Object.entries(CONFIG.routes)) {
    const c = priceOf(model, { inputTokens: avgIn, outputTokens: avgOut }, new Date("2026-12-19T20:00:00Z"));
    total += c.costCNY;
    detail.push({ stage, model, costCNY: c.costCNY });
  }
  return { perRunCNY: Number(total.toFixed(4)), detail };
}
