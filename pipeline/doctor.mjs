// pipeline/doctor.mjs —— 鉴权排障：把 401 定位到「key / 域名 / 环境变量」哪一层
//
//   node pipeline/doctor.mjs

import { CONFIG, chat } from "./llm.mjs";

const mask = (s) => (s ? `${s.slice(0, 10)}…${s.slice(-4)}` : "（未设置）");
const envName = CONFIG.provider.apiKeyEnv;
const key = process.env[envName];
const base = (process.env.LLM_BASE_URL || CONFIG.provider.baseUrl).replace(/\/+$/, "");
const wsBase = CONFIG.provider.baseUrl;
const legacyBase = CONFIG.provider.legacyBaseUrl;

console.log("== 环境 ==");
console.log(`  ${envName}  ${mask(key)}`);
console.log(`  base        ${base}`);
console.log(`  key 形态    ${key?.startsWith("sk-ws-") ? "工作空间 key" : key?.startsWith("sk-") ? "普通 key" : "异常（不像 sk- 开头）"}`);

if (!key) {
  console.log("\n✗ 没读到 key：检查 .env 是否存在、变量名是否拼对。");
  process.exit(1);
}

async function probe(label, url) {
  const started = Date.now();
  try {
    const res = await fetch(`${url}/chat/completions`, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${key}` },
      body: JSON.stringify({
        model: "qwen3.8-flash",
        messages: [{ role: "user", content: "ping" }],
        max_tokens: 4,
      }),
      signal: AbortSignal.timeout(20000),
    });
    const text = await res.text();
    const detail = res.ok ? "ok" : JSON.parse(text || "{}")?.error?.message || text.slice(0, 160);
    console.log(`  ${label.padEnd(12)} ${res.status}  ${Date.now() - started}ms  ${detail}`);
    return res.status;
  } catch (err) {
    console.log(`  ${label.padEnd(12)} ERR  ${err.message}`);
    return 0;
  }
}

console.log("\n== 端点探测 ==");
const a = await probe("专属域名", wsBase);
const b = legacyBase ? await probe("dashscope", legacyBase) : null;

console.log("\n== 业务调用 ==");
try {
  const r = await chat({
    stage: "TOPIC_INIT",
    messages: [{ role: "user", content: "回复两个字：正常" }],
    maxTokens: 32,
  });
  console.log(`  ✓ ${r.model}  ${JSON.stringify(r.text.trim().slice(0, 10))}  ¥${r.costCNY}`);
} catch (err) {
  console.log(`  ✗ ${err.message.slice(0, 300)}`);
}

console.log("\n== 结论 ==");
if (a === 200) {
  console.log("  鉴权正常。若别处仍报 token 错，问题不在百炼，而在调用方：");
  console.log("  · 别的进程注入了旧的 DASHSCOPE_API_KEY/OPENAI_API_KEY（环境变量优先于 .env）");
  console.log("  · 或那段请求打到了中转/其他服务，错误信息是对方透传的");
  console.log("  · PowerShell 里确认：Get-ChildItem Env: | Where-Object Name -match 'API|TOKEN|KEY'");
} else if (a === 401) {
  console.log("  key 被拒。去控制台 API-KEY 页看是否被「重置/禁用」，或重新建一个。");
} else {
  console.log("  网络或域名问题（非鉴权），先确认能访问 maas.aliyuncs.com。");
}
if (b === 401 && a === 200) {
  console.log("  注意：专属域名通、dashscope 拒，说明这个 sk-ws- key 只绑了工作空间域名。");
}
