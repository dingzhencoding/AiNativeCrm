#!/usr/bin/env node
/** Build a user-owned self-contained resume HTML from a copied template shell. */

import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const skillRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const scriptsDir = path.join(skillRoot, 'scripts');
const vendorAssets = path.join(skillRoot, 'assets', 'vendor', 'asu-skills', 'assets');
const templatesDir = path.join(vendorAssets, 'templates-html');

const MIME = {
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml', '.webp': 'image/webp', '.gif': 'image/gif',
};

function resolveVendorAsset(src) {
  const cleaned = src.split(/[?#]/, 1)[0].replace(/^(?:\.\.\/)+/, '');
  const candidates = [
    path.join(vendorAssets, cleaned),
    path.join(vendorAssets, path.basename(cleaned)),
  ];
  return candidates.find((candidate) => fs.existsSync(candidate) && fs.statSync(candidate).isFile());
}

function inlineImages(html) {
  return html.replace(/\bsrc=(['"])([^'"]+)\1/g, (match, quote, src) => {
    if (/^(?:data:|https?:|blob:|#)/i.test(src)) return match;
    const asset = resolveVendorAsset(src);
    if (!asset) throw new Error(`无法内联模板图片: ${src}`);
    const mime = MIME[path.extname(asset).toLowerCase()];
    if (!mime) throw new Error(`不支持的图片格式: ${asset}`);
    const data = fs.readFileSync(asset).toString('base64');
    return `src=${quote}data:${mime};base64,${data}${quote}`;
  });
}

export function listTemplates() {
  return ['asu', ...fs.readdirSync(templatesDir).filter((name) => name.endsWith('.html')).sort()];
}

export function resolveTemplate(value) {
  if (value === 'asu') return { kind: 'asu', source: path.join(vendorAssets, 'asu-resume', 'template.html') };
  const templates = listTemplates().slice(1);
  const normalized = String(value).trim();
  const matched = templates.find((name) => name === normalized)
    ?? templates.find((name) => name.startsWith(normalized.padStart(2, '0') + '-'));
  if (!matched) throw new Error(`未知模板 ${value}; 可用值: ${listTemplates().join(', ')}`);
  return { kind: 'shell', source: path.join(templatesDir, matched) };
}

export function parseBuildArgs(args) {
  const { values } = parseArgs({
    args,
    options: {
      template: { type: 'string', default: 'asu' },
      input: { type: 'string' },
      out: { type: 'string' },
      list: { type: 'boolean', default: false },
    },
  });
  if (values.list) return { list: true };
  if (!values.input || !values.out) throw new Error('用法: --template <asu|编号|文件名> --input <用户内容壳> --out <输出HTML>');
  return {
    list: false,
    template: values.template,
    input: path.resolve(values.input),
    out: path.resolve(values.out),
  };
}

function run() {
  const parsed = parseBuildArgs(process.argv.slice(2));
  if (parsed.list) {
    process.stdout.write(listTemplates().join('\n') + '\n');
    return;
  }
  const template = resolveTemplate(parsed.template);
  if (!fs.existsSync(parsed.input)) throw new Error(`用户内容壳不存在: ${parsed.input}`);
  if (parsed.input === parsed.out) throw new Error('输出不能覆盖用户内容壳');
  if (parsed.out.startsWith(vendorAssets + path.sep)) throw new Error('输出不能写入只读供应商资产目录');
  const builder = template.kind === 'asu' ? 'build-asu-resume.mjs' : 'inline-template.mjs';
  const result = spawnSync(process.execPath, [path.join(scriptsDir, builder), parsed.input, parsed.out], {
    cwd: skillRoot,
    encoding: 'utf8',
  });
  if (result.status !== 0) throw new Error((result.stderr || result.stdout || 'HTML 构建失败').trim());
  const inlined = inlineImages(fs.readFileSync(parsed.out, 'utf8'));
  fs.writeFileSync(parsed.out, inlined);
  process.stdout.write(result.stdout || `已生成 ${parsed.out}\n`);
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    run();
  } catch (error) {
    console.error(`resume build failed: ${error.message}`);
    process.exitCode = 1;
  }
}
