// pipeline/smoke.mjs —— 验证单 key 是否打通所有路由模型
//
//   node pipeline/smoke.mjs --dry     只检查配置（不花 token）
//   node pipeline/smoke.mjs           每个模型真调一次（约 ¥0.05）

import { CONFIG, resolveModel, chat, priceOf } from "./llm.mjs";

const dry = process.argv.includes("--dry");
const stages = Object.keys(CONFIG.routes);

console.log("阶段 → 模型");
for (const s of stages) console.log(`  ${s.padEnd(22)} ${resolveModel(s)}`);

const unique = [...new Set(stages.map(resolveModel))];
console.log(`\n共 ${stages.length} 个阶段，用到 ${unique.length} 个模型：${unique.join(", ")}`);

for (const m of unique) {
  const spec = CONFIG.models[m];
  const line = `  ${m.padEnd(26)} 输入 ${spec.in}${spec.inPeak ? `/${spec.inPeak}忙` : ""}  输出 ${spec.out}${spec.outPeak ? `/${spec.outPeak}忙` : ""}  上下文 ${(spec.ctx / 1000).toFixed(0)}K`;
  console.log(line);
}

if (dry) {
  console.log("\n--dry 结束，未发起请求。");
  process.exit(0);
}

console.log("\n逐个真调 …\n");
let failed = 0;
for (const m of unique) {
  try {
    const r = await chat({
      model: m,
      messages: [{ role: "user", content: "只回复两个字：在线" }],
      maxTokens: 64,
      temperature: 0,
    });
    const flag = r.onlyReasoning ? "  ⚠ 正文为空、只有思维链（调大 maxTokens）" : "";
    console.log(`✅ ${m.padEnd(26)} ${String(r.latencyMs).padStart(5)}ms  ${JSON.stringify(r.text.trim().slice(0, 20))}  ¥${r.costCNY}${flag}`);
  } catch (e) {
    failed++;
    console.log(`❌ ${m.padEnd(26)} ${String(e.message).slice(0, 160)}`);
  }
}

const sample = priceOf("qwen3.7-plus", { inputTokens: 1e6, outputTokens: 1e6 });
console.log(`\n参考单价：qwen3.7-plus 满打满算 1M 输入 + 1M 输出 ≈ ¥${sample.costCNY}`);
console.log(failed ? `\n${failed} 个模型失败，检查 key 权限或模型是否已在百炼开通。` : "\n全部通过。");
process.exit(failed ? 1 : 0);
