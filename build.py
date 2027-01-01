#!/usr/bin/env python3
"""MetaDocs-F 静态站点生成器。

将 mihomo（Meta-Docs）中文文档按 sing-box 文档站的版式生成静态 HTML。
所有页面内容均来自 content/ 下的真实文档，不添加任何虚构内容。
"""
import json
import unicodedata
import os
import re
import html as html_mod
import shutil
from html.parser import HTMLParser
from pathlib import Path

import markdown as md_lib
from pygments import highlight as pyg_highlight
from pygments.lexers import get_lexer_by_name
from pygments.formatters import HtmlFormatter

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
OUT = ROOT / "_site"

# 站点根前缀：GitHub Pages 项目页部署在 /<repo>/ 下
REPO_NAME = os.environ.get("GITHUB_REPOSITORY", "").split("/")[-1] or "MetaDocs-F"
BASE = os.environ.get("BASE_URL", "/" + REPO_NAME + "/").rstrip("/")

BRAND = "mihomo"
REPO_URL = "https://github.com/MetaCubeX/mihomo"


def U(p: str) -> str:
    """内部 URL 加上站点前缀。p 以 / 开头。"""
    if not p:
        return BASE + "/"
    return BASE + p


# ---------------------------------------------------------------------------
# 导航：信息架构与 sing-box 文档（zh-Hans）一致，页面全部为 mihomo 真实文档
# 节点字段: title, source(content/ 下相对路径), url(输出路径), children
# ---------------------------------------------------------------------------

def P(title, source, url):
    return {"title": title, "source": source, "url": url, "children": []}


def F(title, url, children):
    return {"title": title, "source": None, "url": url, "children": children}


NAV = [
    F("开始", "/docs/", [
        P("开始", "index.md", "/docs/"),
        P("常见问题", "startup/faq.md", "/docs/faq/"),
        P("API", "api/index.md", "/docs/api/"),
        P("群组", "groups.md", "/docs/groups/"),
    ]),
    F("安装", "/docs/installation/", [
        P("安装", "startup/index.md", "/docs/installation/"),
        P("创建运行服务", "startup/service/index.md", "/docs/installation/service/"),
    ]),
    F("图形界面客户端", "/docs/clients/", [
        P("图形界面客户端", "startup/client/index.md", "/docs/clients/"),
        P("三方工具/客户端", "startup/client/client.md", "/docs/clients/third-party/"),
        P("Web 面板", "startup/web.md", "/docs/clients/web-panel/"),
    ]),
    F("手册", "/docs/manual/", [
        P("手册", "handbook/index.md", "/docs/manual/"),
        P("语法", "handbook/syntax.md", "/docs/manual/syntax/"),
        P("DNS", "handbook/dns.md", "/docs/manual/dns/"),
        F("yq", "/docs/manual/yq/", [
            P("简介", "handbook/yq/index.md", "/docs/manual/yq/"),
            P("命令", "handbook/yq/commands.md", "/docs/manual/yq/commands/"),
            P("格式", "handbook/yq/formats.md", "/docs/manual/yq/formats/"),
            P("实用配方", "handbook/yq/recipes.md", "/docs/manual/yq/recipes/"),
            P("技巧与排错", "handbook/yq/tips.md", "/docs/manual/yq/tips/"),
            P("操作符索引", "handbook/yq/operator-index.md", "/docs/manual/yq/operator-index/"),
            F("操作符", "/docs/manual/yq/operators/", [
                P("遍历与读取", "handbook/yq/operators-traverse.md", "/docs/manual/yq/operators-traverse/"),
                P("选择与测试", "handbook/yq/operators-select.md", "/docs/manual/yq/operators-select/"),
                P("构造与更新", "handbook/yq/operators-update.md", "/docs/manual/yq/operators-update/"),
                P("聚合计算", "handbook/yq/operators-aggregate.md", "/docs/manual/yq/operators-aggregate/"),
                P("字符串与编码", "handbook/yq/operators-string.md", "/docs/manual/yq/operators-string/"),
                P("系统与变量", "handbook/yq/operators-system.md", "/docs/manual/yq/operators-system/"),
                P("文档与元数据", "handbook/yq/operators-advanced.md", "/docs/manual/yq/operators-advanced/"),
            ]),
        ]),
    ]),
    F("配置", "/docs/configuration/", [
        P("引言", "config/index.md", "/docs/configuration/"),
        P("快捷配置", "example/conf.md", "/docs/configuration/quick-config/"),
        P("完整示例", "example/index.md", "/docs/configuration/example/"),
        P("全局配置", "config/general.md", "/docs/configuration/general/"),
        F("DNS", "/docs/configuration/dns/", [
            P("DNS 配置", "config/dns/index.md", "/docs/configuration/dns/"),
            P("DNS 类型", "config/dns/type.md", "/docs/configuration/dns/type/"),
            P("hosts", "config/dns/hosts.md", "/docs/configuration/dns/hosts/"),
            P("解析流程", "config/dns/diagram.md", "/docs/configuration/dns/diagram/"),
        ]),
        P("域名嗅探", "config/sniff/index.md", "/docs/configuration/sniff/"),
        F("入站", "/docs/configuration/inbound/", [
            P("入站配置", "config/inbound/index.md", "/docs/configuration/inbound/"),
            P("代理端口", "config/inbound/port.md", "/docs/configuration/inbound/port/"),
            P("Tun", "config/inbound/tun.md", "/docs/configuration/inbound/tun/"),
            F("listeners", "/docs/configuration/inbound/listeners/", [
                P("通用字段", "config/inbound/listeners/index.md", "/docs/configuration/inbound/listeners/"),
                P("http", "config/inbound/listeners/http.md", "/docs/configuration/inbound/listeners/http/"),
                P("socks", "config/inbound/listeners/socks.md", "/docs/configuration/inbound/listeners/socks/"),
                P("mixed", "config/inbound/listeners/mixed.md", "/docs/configuration/inbound/listeners/mixed/"),
                P("redirect", "config/inbound/listeners/redirect.md", "/docs/configuration/inbound/listeners/redirect/"),
                P("tproxy", "config/inbound/listeners/tproxy.md", "/docs/configuration/inbound/listeners/tproxy/"),
                P("tun", "config/inbound/listeners/tun.md", "/docs/configuration/inbound/listeners/tun/"),
                P("Shadowsocks", "config/inbound/listeners/ss.md", "/docs/configuration/inbound/listeners/ss/"),
                P("VMess", "config/inbound/listeners/vmess.md", "/docs/configuration/inbound/listeners/vmess/"),
                P("VLESS", "config/inbound/listeners/vless.md", "/docs/configuration/inbound/listeners/vless/"),
                P("Trojan", "config/inbound/listeners/trojan.md", "/docs/configuration/inbound/listeners/trojan/"),
                P("AnyTLS", "config/inbound/listeners/anytls.md", "/docs/configuration/inbound/listeners/anytls/"),
                P("Naive", "config/inbound/listeners/naive.md", "/docs/configuration/inbound/listeners/naive/"),
                P("Mieru", "config/inbound/listeners/mieru.md", "/docs/configuration/inbound/listeners/mieru/"),
                P("Sudoku", "config/inbound/listeners/sudoku.md", "/docs/configuration/inbound/listeners/sudoku/"),
                P("TUIC v4", "config/inbound/listeners/tuic-v4.md", "/docs/configuration/inbound/listeners/tuic-v4/"),
                P("TUIC v5", "config/inbound/listeners/tuic-v5.md", "/docs/configuration/inbound/listeners/tuic-v5/"),
                P("ShadowQUIC", "config/inbound/listeners/shadowquic.md", "/docs/configuration/inbound/listeners/shadowquic/"),
                P("Hysteria2", "config/inbound/listeners/hysteria2.md", "/docs/configuration/inbound/listeners/hysteria2/"),
                P("Hysteria2 Realm", "config/inbound/listeners/hysteria2-realm.md", "/docs/configuration/inbound/listeners/hysteria2-realm/"),
                P("TrustTunnel", "config/inbound/listeners/trusttunnel.md", "/docs/configuration/inbound/listeners/trusttunnel/"),
                P("tunnel", "config/inbound/listeners/tunnel.md", "/docs/configuration/inbound/listeners/tunnel/"),
                P("Snell", "config/inbound/listeners/snell.md", "/docs/configuration/inbound/listeners/snell/"),
            ]),
        ]),
        F("出站代理", "/docs/configuration/outbound/", [
            P("通用字段", "config/proxies/index.md", "/docs/configuration/outbound/"),
            P("TLS 配置", "config/proxies/tls.md", "/docs/configuration/outbound/tls/"),
            P("传输层配置", "config/proxies/transport.md", "/docs/configuration/outbound/transport/"),
            P("dialer-proxy", "config/proxies/dialer-proxy.md", "/docs/configuration/outbound/dialer-proxy/"),
            P("内置代理策略", "config/proxies/built-in.md", "/docs/configuration/outbound/built-in/"),
            P("Rematch", "config/proxies/rematch.md", "/docs/configuration/outbound/rematch/"),
            P("DIRECT", "config/proxies/direct.md", "/docs/configuration/outbound/direct/"),
            P("DNS", "config/proxies/dns.md", "/docs/configuration/outbound/dns/"),
            P("HTTP", "config/proxies/http.md", "/docs/configuration/outbound/http/"),
            P("SOCKS", "config/proxies/socks.md", "/docs/configuration/outbound/socks/"),
            P("Shadowsocks", "config/proxies/ss.md", "/docs/configuration/outbound/ss/"),
            P("ShadowsocksR", "config/proxies/ssr.md", "/docs/configuration/outbound/ssr/"),
            P("Snell", "config/proxies/snell.md", "/docs/configuration/outbound/snell/"),
            P("VMess", "config/proxies/vmess.md", "/docs/configuration/outbound/vmess/"),
            P("VLESS", "config/proxies/vless.md", "/docs/configuration/outbound/vless/"),
            P("Trojan", "config/proxies/trojan.md", "/docs/configuration/outbound/trojan/"),
            P("AnyTLS", "config/proxies/anytls.md", "/docs/configuration/outbound/anytls/"),
            P("Naive", "config/proxies/naive.md", "/docs/configuration/outbound/naive/"),
            P("Mieru", "config/proxies/mieru.md", "/docs/configuration/outbound/mieru/"),
            P("Sudoku", "config/proxies/sudoku.md", "/docs/configuration/outbound/sudoku/"),
            P("Hysteria", "config/proxies/hysteria.md", "/docs/configuration/outbound/hysteria/"),
            P("Hysteria2", "config/proxies/hysteria2.md", "/docs/configuration/outbound/hysteria2/"),
            P("TUIC", "config/proxies/tuic.md", "/docs/configuration/outbound/tuic/"),
            P("ShadowQUIC", "config/proxies/shadowquic.md", "/docs/configuration/outbound/shadowquic/"),
            P("WireGuard", "config/proxies/wg.md", "/docs/configuration/outbound/wireguard/"),
            P("EasyTier", "config/proxies/easytier.md", "/docs/configuration/outbound/easytier/"),
            P("Tailscale", "config/proxies/tailscale.md", "/docs/configuration/outbound/tailscale/"),
            P("SSH", "config/proxies/ssh.md", "/docs/configuration/outbound/ssh/"),
            P("MASQUE", "config/proxies/masque.md", "/docs/configuration/outbound/masque/"),
            P("TrustTunnel", "config/proxies/trusttunnel.md", "/docs/configuration/outbound/trusttunnel/"),
            P("ZeroTier", "config/proxies/zerotier.md", "/docs/configuration/outbound/zerotier/"),
            P("OpenVPN", "config/proxies/openvpn.md", "/docs/configuration/outbound/openvpn/"),
        ]),
        F("代理集合", "/docs/configuration/proxy-providers/", [
            P("代理集合配置", "config/proxy-providers/index.md", "/docs/configuration/proxy-providers/"),
            P("代理集合内容", "config/proxy-providers/content.md", "/docs/configuration/proxy-providers/content/"),
        ]),
        F("代理组", "/docs/configuration/proxy-groups/", [
            P("代理组配置", "config/proxy-groups/index.md", "/docs/configuration/proxy-groups/"),
            P("内置代理组", "config/proxy-groups/built-in.md", "/docs/configuration/proxy-groups/built-in/"),
            P("手动选择", "config/proxy-groups/select.md", "/docs/configuration/proxy-groups/select/"),
            P("自动选择", "config/proxy-groups/url-test.md", "/docs/configuration/proxy-groups/url-test/"),
            P("自动回退", "config/proxy-groups/fallback.md", "/docs/configuration/proxy-groups/fallback/"),
            P("负载均衡", "config/proxy-groups/load-balance.md", "/docs/configuration/proxy-groups/load-balance/"),
            P("链式代理", "config/proxy-groups/relay.md", "/docs/configuration/proxy-groups/relay/"),
        ]),
        P("路由规则", "config/rules/index.md", "/docs/configuration/rules/"),
        F("规则集合", "/docs/configuration/rule-providers/", [
            P("规则集合配置", "config/rule-providers/index.md", "/docs/configuration/rule-providers/"),
            P("规则集合内容", "config/rule-providers/content.md", "/docs/configuration/rule-providers/content/"),
        ]),
        P("子规则", "config/sub-rule.md", "/docs/configuration/sub-rule/"),
        P("流量隧道", "config/tunnels.md", "/docs/configuration/tunnels/"),
        P("NTP", "config/ntp/index.md", "/docs/configuration/ntp/"),
        P("实验性配置", "config/experimental.md", "/docs/configuration/experimental/"),
    ]),
]

# 源文件路径 -> 节点
SRC_MAP = {}


def index_nav(nodes):
    for n in nodes:
        if n["source"]:
            SRC_MAP[n["source"]] = n
        index_nav(n["children"])


index_nav(NAV)

# 每个源文件所在目录的前缀映射（用于相对链接解析）：目录 -> 输出 URL
DIR_URL = {}
for src, node in SRC_MAP.items():
    d = str(Path(src).parent)
    DIR_URL.setdefault(d, node["url"])

# 特殊映射：目录本身即索引页
DIR_URL.update({
    ".": "/docs/",
    "startup": "/docs/installation/",
    "config": "/docs/configuration/",
})

# ---------------------------------------------------------------------------
# Markdown 处理
# ---------------------------------------------------------------------------

MD = md_lib.Markdown(
    extensions=["tables", "fenced_code", "sane_lists", "attr_list", "md_in_html"],
    extension_configs={},
)

TAB_LINE = re.compile(r'^===\s*"([^"]+)"\s*$')
ADM_LINE = re.compile(r'^!!!\s*([\w-]+)(?:\s+"([^"]*)")?\s*$')
ADM_LABELS = {
    "note": "注", "info": "信息", "tip": "提示", "warning": "警告",
    "danger": "危险", "example": "示例", "success": "成功", "question": "问题",
}

FENCE_ATTR = re.compile(r'^(\s*)```\{\.([\w-]+)[^}]*\}\s*$')
FRONT_MATTER = re.compile(r"^---\s*\n.*?\n---\s*\n", re.S)


def parse_front_matter(text):
    fm = {}
    m = FRONT_MATTER.match(text)
    if m:
        block = m.group(0)
        text = text[m.end():]
        cur = None
        for line in block.splitlines()[1:-1]:
            if re.match(r"^\s*-\s+", line) and cur:
                fm.setdefault(cur, []).append(line.strip()[2:].strip())
            else:
                m2 = re.match(r"^([\w-]+):\s*$", line)
                m3 = re.match(r"^([\w-]+):\s*(.*)$", line)
                if m2:
                    cur = m2.group(1)
                    fm[cur] = []
                elif m3:
                    cur = m3.group(1)
                    fm[cur] = m3.group(2)
    return fm, text


def rewrite_link(target, src_dir):
    """把 markdown 链接目标改写为站点 URL。返回 None 表示不改写。"""
    t = target.strip()
    if t.startswith("http://") or t.startswith("https://") or t.startswith("#") or t.startswith("mailto:"):
        return None
    if t.startswith("/"):
        # 站内绝对路径（少见），尝试映射
        t2 = t.strip("/")
        if t2 in SRC_MAP or (t2 + ".md") in SRC_MAP:
            key = t2 if t2 in SRC_MAP else t2 + ".md"
            return U(SRC_MAP[key]["url"])
        return None
    # 相对路径（可能带锚点，可能误带结尾斜杠）
    anchor = ""
    base = t
    if "#" in base:
        base, anchor = base.split("#", 1)
        anchor = "#" + anchor
    base = base.rstrip("/")
    if not base:
        return anchor or None
    if base.endswith(".md"):
        resolved = os.path.normpath(str(src_dir / base))
        node = SRC_MAP.get(resolved)
        if node:
            return U(node["url"]) + anchor
        # 目录索引式引用 index.md
        return None
    # 图片等静态资源
    resolved = os.path.normpath(str(src_dir / base))
    if (CONTENT / resolved).exists() and "assets/" in str(resolved):
        rel = str(resolved).split("assets/", 1)[1]
        return U("/assets/" + rel) + anchor
    return None


LINK_RE = re.compile(r"(\]\()([^)\s]+)(\)|\s\"[^)]*\)\))")


REF_RE = re.compile(r"(?m)^(\s*\[[^\]]+\]:\s*)(<[^>]+>|\S+)([ \t]+.*)?$")


def rewrite_links(text, src_rel):
    src_dir = Path(src_rel).parent

    def repl(m):
        target = m.group(2)
        new = rewrite_link(target, src_dir)
        if new is None:
            return m.group(0)
        return m.group(1) + new + m.group(3)

    text = LINK_RE.sub(repl, text)

    def repl_ref(m):
        target = m.group(2).strip("<>")
        new = rewrite_link(target, src_dir)
        if new is None:
            return m.group(0)
        return m.group(1) + new + (m.group(3) or "")

    return REF_RE.sub(repl_ref, text)


def slugify_unicode(value, separator="-"):
    return re.sub(r"\s+", separator, value.strip()).strip(separator).lower()


LINK_RE = re.compile(r"(\]\()([^)\s]+)(\)|\s\"[^)]*\)\))")


def extract_blocks(text):
    """递归处理顶层 tab / admonition 块，转成 HTML 占位符。"""
    lines = text.split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if TAB_LINE.match(line):
            tabs = []
            while i < len(lines) and TAB_LINE.match(lines[i]):
                title = TAB_LINE.match(lines[i]).group(1)
                i += 1
                content = []
                while i < len(lines):
                    l2 = lines[i]
                    if TAB_LINE.match(l2):
                        break
                    if l2.strip() == "":
                        # 空行：向后看是否还有本 tab 的缩进内容
                        nxt = i + 1
                        if nxt < len(lines) and (lines[nxt].startswith("    ") or TAB_LINE.match(lines[nxt])):
                            content.append(l2)
                            i += 1
                            continue
                        content.append(l2)
                        i += 1
                        break
                    if l2.startswith("    "):
                        content.append(l2[4:])
                        i += 1
                    else:
                        break
                tabs.append((title, "\n".join(content).strip("\n")))
            html = '<div class="tabs">'
            for title, inner in tabs:
                html += '<section data-tab="%s">%s</section>' % (
                    html_mod.escape(title), render_inner(inner))
            html += "</div>"
            blocks.append(html)
            continue
        if ADM_LINE.match(line):
            m = ADM_LINE.match(line)
            typ = m.group(1)
            title = m.group(2) or ADM_LABELS.get(typ, "")
            i += 1
            content = []
            while i < len(lines):
                l2 = lines[i]
                if l2.strip() == "":
                    nxt = i + 1
                    if nxt < len(lines) and (lines[nxt].startswith("    ") or ADM_LINE.match(lines[nxt]) or TAB_LINE.match(lines[nxt])):
                        content.append(l2)
                        i += 1
                        continue
                    content.append(l2)
                    i += 1
                    break
                if l2.startswith("    "):
                    content.append(l2[4:])
                    i += 1
                else:
                    break
            html = '<aside data-type="%s" data-title="%s">%s</aside>' % (
                html_mod.escape(typ), html_mod.escape(title), render_inner("\n".join(content).strip("\n")))
            blocks.append(html)
            continue
        blocks.append(line)
        i += 1
    return "\n".join(blocks)


def render_inner(text):
    """渲染块内部（可能又含嵌套 tab / admonition）。"""
    text = extract_blocks(text)
    MD.reset()
    return MD.convert(text)


ICON_RE = re.compile(r":(material|octicons)-([a-z0-9-]+):")


def inline_icons(text):
    """mkdocs 图标语法 :material-x: / :octicons-x-24: -> 内联 SVG。"""
    def repl(m):
        name = m.group(2)
        f = ROOT / "assets" / "icons" / ("%s-%s.svg" % (m.group(1), name))
        if not f.exists():
            return m.group(0)
        svg = f.read_text(encoding="utf-8")
        svg = re.sub(r"<svg([^>]*)>", lambda s: '<span class="md-icon"><svg%s>' % s.group(1), svg, count=1)
        svg = svg.replace("</svg>", "</svg></span>", 1)
        svg = svg.replace("<svg", '<svg aria-hidden="true" focusable="false"', 1)
        return svg

    return ICON_RE.sub(repl, text)


def preprocess_md(text, src_rel):
    text = rewrite_links(text, src_rel)
    text = inline_icons(text)
    # 代码围栏属性：```{.yaml linenums="1"} -> ```yaml
    out_lines = []
    for line in text.split("\n"):
        m = FENCE_ATTR.match(line)
        out_lines.append((m.group(1) + "```" + m.group(2)) if m else line)
    text = "\n".join(out_lines)
    # mermaid 图
    text = re.sub(
        r"```mermaid\n(.*?)\n```",
        lambda m: '<div class="diagram"><pre class="mermaid">%s</pre></div>' % m.group(1),
        text, flags=re.S)
    return text


H1_RE = re.compile(r"^#\s+(.+)\s*$", re.M)
HEAD_IDS = {}



class HeadingSlugger:
    """复刻 mkdocs (pymdownx.slugs) 的标题 id 规则：
    ASCII slug 小写连字符；中文等空 slug -> _N（页内第 N 个空 slug 标题，含 h1）；
    重复 slug 追加 _1/_2。与 wiki.metacubex.one 实测一致。"""

    def __init__(self):
        self.used = {}
        self.empty_n = 0

    def slug(self, text):
        text = re.sub(r"<[^>]+>", "", text)
        text = html_mod.unescape(text)
        text = unicodedata.normalize("NFKC", text)
        text = text.encode("ascii", "ignore").decode("ascii").strip().lower()
        text = re.sub(r"[^\w\s-]", "", text, flags=re.A)
        text = re.sub(r"[-\s]+", "-", text).strip("-")
        if not text:
            self.empty_n += 1
            return "_%d" % self.empty_n
        n = self.used.get(text, 0)
        self.used[text] = n + 1
        return text if n == 0 else "%s_%d" % (text, n)


def add_heading_ids(html, slugger):
    """为 h2/h3 生成 id，并收集目录。"""
    toc = []
    pattern = re.compile(r"<(h[23])>(.*?)</\1>", re.S)

    def strip_tags(s):
        return re.sub(r"<[^>]+>", "", s)

    def repl(m):
        tag, inner = m.group(1), m.group(2)
        text = strip_tags(inner)
        slug = slugger.slug(text)
        toc.append((int(tag[1]), slug, text))
        return "<%s id=\"%s\">%s</%s>" % (tag, html_mod.escape(slug), inner, tag)

    html = pattern.sub(repl, html)
    return html, toc


CODE_RE = re.compile(r"<pre><code(?: class=\"language-([\w+-]+)\")?>(.*?)</code></pre>", re.S)
UNESCAPE = html_mod.unescape


def highlight_code(html):
    def repl(m):
        lang, code = m.group(1), m.group(2)
        code = UNESCAPE(code)
        if not lang:
            return "<pre><code>%s</code></pre>" % html_mod.escape(code)
        try:
            lexer = get_lexer_by_name(lang, stripall=False)
        except Exception:
            return "<pre><code>%s</code></pre>" % html_mod.escape(code)
        formatter = HtmlFormatter(nowrap=True)
        body = pyg_highlight(code, lexer, formatter).rstrip("\n")
        return '<pre class="highlight"><code>%s</code></pre>' % body

    return CODE_RE.sub(repl, html)


def nav_children_of(url):
    for n2 in NAV:
        hit = {}

        def walk(ns):
            for c in ns:
                if c["url"] == url:
                    hit["children"] = c["children"]
                walk(c.get("children", []))

        walk(n2["children"])
        if "children" in hit:
            return hit["children"]
    return []

def fill_empty_body(url, body, toc):
    """源文档无正文的页面：显示子页目录或「暂无内容」提示（纯导航，不捏造内容）。"""
    if body.strip():
        return body, toc
    children = [c for c in nav_children_of(url) if c["url"] != url]
    if children:
        items = "".join(
            '<li><a href="%s">%s</a></li>' % (U(c["url"]), html_mod.escape(c["title"]))
            for c in children)
        return ('<aside class="admonition" data-type="note" data-title="本节包含以下内容">'
                '<ul class="folder-index">%s</ul></aside>' % items), toc
    return ('<aside class="admonition" data-type="note" data-title="提示">'
            '<p>本文档暂无内容。</p></aside>'), toc


def render_page(src_rel):
    path = CONTENT / src_rel
    text = path.read_text(encoding="utf-8")
    fm, text = parse_front_matter(text)
    node = SRC_MAP[src_rel]
    # 提取首个 h1 作为页面标题
    h1m = H1_RE.search(text)
    if h1m and len(h1m.group(1)) < 80:
        title = h1m.group(1).strip()
        text = text[:h1m.start()] + text[h1m.end():]
        text = text.lstrip("\n")
    else:
        title = node["title"]
    text = preprocess_md(text, src_rel)
    slugger = HeadingSlugger()
    h1id = slugger.slug(title)
    body_html = render_inner(text)
    body_html = highlight_code(body_html)
    body_html, toc = add_heading_ids(body_html, slugger)
    hide_toc = "toc" in (fm.get("hide") or [])
    return node, title, body_html, toc, hide_toc, h1id


# ---------------------------------------------------------------------------
# HTML 模板
# ---------------------------------------------------------------------------

ICON_SUN = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>'
ICON_MOON = '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'


def render_sidebar(current_url):
    """渲染当前分区（与 sing-box 一致，侧边栏只显示当前根分区）。"""
    section = None
    for s in NAV:
        if current_url.startswith(s["url"]):
            if section is None or len(s["url"]) > len(section["url"]):
                section = s
    if section is None:
        section = NAV[0]
    parts = ['<div class="sidebar-nav">']
    for n in section["children"]:
        parts.append(render_sidebar_item(n, current_url))
    parts.append("</div>")
    return "".join(parts)


ICON_CHEVRON = ('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
                'stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')


def folder_has_page(n):
    """文件夹是否有自己的 index 页（source 或首个子页与其 url 相同）。"""
    if n.get("source"):
        return True
    return any(c["url"] == n["url"] for c in n["children"])


def render_sidebar_item(n, current_url):
    is_current = n["url"] == current_url
    if n["children"]:
        # 当前页是否位于该子树内（含自身），是则自动展开
        in_path = is_current or current_url.startswith(n["url"])
        open_cls = " open" if in_path else ""
        head = ('<div class="folder-head%s">' % (" active" if is_current else ""))
        if folder_has_page(n):
            head += '<a class="sidebar-item" href="%s">%s</a>' % (U(n["url"]), html_mod.escape(n["title"]))
        else:
            head += '<span class="sidebar-item">%s</span>' % html_mod.escape(n["title"])
        head += ('<button class="folder-toggle" type="button" aria-expanded="%s" '
                 'aria-label="展开或折叠子目录">%s</button>' % ("true" if in_path else "false", ICON_CHEVRON))
        head += "</div>"
        inner = "".join(render_sidebar_item(c, current_url) for c in n["children"])
        return ('<li class="sidebar-folder%s">%s<ul class="folder-children">%s</ul></li>'
                % (open_cls, head, inner))
    cls = " active" if is_current else ""
    return '<li%s><a class="sidebar-item" href="%s">%s</a></li>' % (
        cls, U(n["url"]), html_mod.escape(n["title"]))


def render_toc(toc, hide):
    if hide or not toc:
        return ""
    items = []
    for level, slug, text in toc:
        items.append('<li class="toc-l%d"><a href="#%s">%s</a></li>' % (level, html_mod.escape(slug), html_mod.escape(text)))
    return '<div class="toc" id="nd-toc"><p class="toc-title">本页目录</p><ul>%s</ul></div>' % "".join(items)


DOC_TEMPLATE = """<!doctype html>
<html lang="zh-Hans" dir="ltr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {brand}</title>
<meta name="description" content="{description}">
<link rel="icon" href="{base}/assets/logo.webp">
<link rel="stylesheet" href="{base}/assets/app.css">
<script type="module" src="{base}/assets/app.js"></script>
<body class="flex flex-col min-h-screen">
{header}
{layout}
</body>
</html>
"""

HEADER_HOME = """<nav class="static-nav"><a href="{base}/docs/"><img class="brand-logo" src="{base}/assets/logo.webp" alt="">{brand}</a><a href="{base}/">目录</a><span class="nav-actions"><a href="{repo}" aria-label="GitHub">GitHub</a><button id="theme-toggle" aria-label="切换主题" data-sun="{sun}" data-moon="{moon}"></button></span></nav>"""

HEADER_DOCS = """<header class="docs-header"><nav class="brand-bar"><a class="brand" href="{base}/docs/"><img class="brand-logo" src="{base}/assets/logo.webp" alt="">{brand}</a><span class="nav-actions"><button class="nav-search" type="button">搜索<kbd>Ctrl K</kbd></button><a href="{repo}" aria-label="GitHub">GitHub</a><button id="theme-toggle" aria-label="切换主题" data-sun="{sun}" data-moon="{moon}"></button></span></nav><nav class="section-tabs">{tabs}</nav></header>"""

DOCS_LAYOUT = """<div class="docs-layout" id="nd-docs-layout">
<aside class="sidebar" id="nd-sidebar">{sidebar}</aside>
<main>
{main_content}
</main>
{toc}
</div>
"""

SIMPLE_LAYOUT = """<main>
{main_content}
</main>
"""


def section_tabs(current_url):
    parts = []
    active_section = None
    for s in NAV:
        if current_url.startswith(s["url"]):
            if active_section is None or len(s["url"]) > len(active_section["url"]):
                active_section = s
    for s in NAV:
        active = s is active_section
        parts.append('<a href="%s"%s>%s</a>' % (
            U(s["url"]), ' class="active"' if active else "", html_mod.escape(s["title"])))
    return "".join(parts)


def doc_page(title, description, sidebar, main_content, toc_html, current_url="/docs/"):
    header = HEADER_DOCS.format(base=BASE, brand=BRAND, repo=REPO_URL,
                                sun=html_mod.escape(ICON_SUN, quote=True),
                                moon=html_mod.escape(ICON_MOON, quote=True),
                                tabs=section_tabs(current_url))
    layout = DOCS_LAYOUT.format(sidebar=sidebar, main_content=main_content, toc=toc_html)
    return DOC_TEMPLATE.format(
        title=title, brand=BRAND, description=html_mod.escape(description or ""),
        base=BASE, header=header, layout=layout)


def simple_page(title, description, main_content):
    header = HEADER_HOME.format(base=BASE, brand=BRAND, repo=REPO_URL,
                                sun=html_mod.escape(ICON_SUN, quote=True),
                                moon=html_mod.escape(ICON_MOON, quote=True))
    layout = SIMPLE_LAYOUT.format(main_content=main_content)
    return DOC_TEMPLATE.format(
        title=title, brand=BRAND, description=html_mod.escape(description or ""),
        base=BASE, header=header, layout=layout)


def write_page(url, title, body_html, toc_html, description, h1id):
    path = OUT / url.lstrip("/")
    if url.endswith("/"):
        path = path / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    main_content = '<h1 id="%s">%s</h1>\n<article class="prose">%s</article>' % (
        h1id, html_mod.escape(title), body_html)
    if url == "/docs/":
        home_html = build_home_cards(description)
        main_content = home_html + '\n<article class="prose">%s</article>' % body_html
        toc_html = ""
    if url == "/docs/":
        html = simple_page(title, description, main_content)
    else:
        html = doc_page(title, description, render_sidebar(url), main_content, toc_html, url)
    path.write_text(html, encoding="utf-8")


HOME_CARDS = [
    ("/docs/installation/", "download", "安装"),
    ("/docs/clients/", "monitor-smartphone", "图形界面客户端"),
    ("/docs/configuration/", "boxes", "配置"),
    ("/docs/manual/", "book-open", "手册"),
    ("/docs/api/", "code", "API"),
    ("/docs/faq/", "circle-help", "常见问题"),
]

HOME_ICONS = {
    "download": '<path d="M12 15V3"/><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5"/>',
    "monitor-smartphone": '<path d="M18 8V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h8"/><path d="M10 19v-3.96 3.15"/><path d="M7 19h5"/><rect width="6" height="10" x="16" y="12" rx="2"/>',
    "boxes": '<path d="M2.97 12.92A2 2 0 0 0 2 14.63v3.24a2 2 0 0 0 .97 1.71l3 1.8a2 2 0 0 0 2.06 0L12 19v-5.5l-5-3-4.03 2.42Z"/><path d="m7 16.5-4.74-2.85"/><path d="m7 16.5 5-3"/><path d="M7 16.5v5.17"/><path d="M12 13.5V19l3.97 2.38a2 2 0 0 0 2.06 0l3-1.8a2 2 0 0 0 .97-1.71v-3.24a2 2 0 0 0-.97-1.71L17 10.5l-5 3Z"/><path d="m17 16.5-5-3"/><path d="m17 16.5 4.74-2.85"/><path d="M17 16.5v5.17"/><path d="M7.97 4.42A2 2 0 0 0 7 6.13v4.37l5 3 5-3V6.13a2 2 0 0 0-.97-1.71l-3-1.8a2 2 0 0 0-2.06 0l-3 1.8Z"/><path d="M12 8 7.26 5.15"/><path d="m12 8 4.74-2.85"/><path d="M12 13.5V8"/>',
    "book-open": '<path d="M12 5v16"/><path d="M20.001 19A2 2 0 0022 17V5a2 2 0 00-1.999-2L16 3.002A5 5 0 0012 5a5 5 0 00-4-2H4a2 2 0 00-2 2v12a2 2 0 001.999 2H8a5 5 0 014 2 5 5 0 014-2z"/>',
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "circle-help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><path d="M12 17h.01"/>',
}


def build_home_cards(description):
    card_html = []
    for href, icon, label in HOME_CARDS:
        card_html.append(
            '<a href="%s"><svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg><span>%s</span>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 7h10v10"/><path d="M7 17 17 7"/></svg></a>'
            % (U(href), HOME_ICONS[icon], label))
    return (
        '<div class="home"><header><h1 id="开始">%s</h1><p>%s</p></header><nav>%s</nav></div>'
        % (BRAND, html_mod.escape(description), "".join(card_html)))


def first_paragraph_text(html):
    m = re.search(r"<p>(.*?)</p>", html, re.S)
    if not m:
        return ""
    return re.sub(r"<[^>]+>", "", m.group(1)).strip()[:120]


def build():
    # 1. 资产
    shutil.copytree(CONTENT / "assets", OUT / "assets", dirs_exist_ok=True)
    shutil.copy(ROOT / "assets" / "app.css", OUT / "assets" / "app.css")
    shutil.copy(ROOT / "assets" / "app.js", OUT / "assets" / "app.js")
    with open(OUT / "assets" / "app.css", "a", encoding="utf-8") as f:
        f.write((ROOT / "assets" / "pygments.css").read_text(encoding="utf-8"))

    # 2. 文档页
    pages = {}
    for src, node in SRC_MAP.items():
        node_, title, body, toc, hide_toc, h1id = render_page(src)
        pages[node["url"]] = (node_, title, body, toc, hide_toc, h1id)

    for url, (node, title, body, toc, hide_toc, h1id) in pages.items():
        body, toc = fill_empty_body(url, body, toc)
        toc_html = render_toc(toc, hide_toc)
        desc = first_paragraph_text(body)
        write_page(url, title, body, toc_html, desc, h1id)
        print("built", url)

    # 2.5 无 index 的文件夹：生成子页目录页
    build_folder_indexes()

    # 3. 目录页（/）
    build_directory()
    # 4. 404
    build_404()
    # 5. search 索引
    build_search_index(pages)
    print("done:", OUT)



def collect_folder_indexes(nodes, out):
    for n in nodes:
        if n["children"] and not folder_has_page(n):
            out.append(n)
        collect_folder_indexes(n.get("children", []), out)


def build_folder_indexes():
    folders = []
    collect_folder_indexes(NAV, folders)
    for n in folders:
        items = []

        def collect(children):
            for c in children:
                if c["children"]:
                    if folder_has_page(c):
                        items.append((0, c["title"], c["url"]))
                    collect(c["children"])
                else:
                    items.append((0, c["title"], c["url"]))

        collect(n["children"])
        body = ['<ul class="folder-index">']
        for _, title, u in items:
            body.append('<li><a href="%s">%s</a></li>' % (U(u), html_mod.escape(title)))
        body.append("</ul>")
        h1id = HeadingSlugger().slug(n["title"])
        main_html = '<h1 id="%s">%s</h1>\n<article class="prose"><p>本节包含以下内容：</p>%s</article>' % (
            h1id, html_mod.escape(n["title"]), "".join(body))
        toc_html = ""
        html = doc_page(n["title"], "", render_sidebar(n["url"]), main_content=main_html,
                        toc_html=toc_html, current_url=n["url"])
        path = OUT / n["url"].lstrip("/") / "index.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
        print("built folder index", n["url"])


def build_directory():
    groups = []

    def collect(children, items):
        for n in children:
            if n["children"]:
                items.append((n["title"], None))
                collect(n["children"], items)
            else:
                items.append((n["title"], n["url"]))

    for s in NAV:
        items = []
        collect(s["children"], items)
        groups.append((s["title"], s["url"], items))
    body = ['<div class="directory">']
    for name, url, items in groups:
        body.append('<h2 id="%s">%s</h2>' % (slugify_unicode(name), html_mod.escape(name)))
        body.append("<ul>")
        for title, u in items:
            if u:
                body.append('<li><a href="%s">%s</a></li>' % (U(u), html_mod.escape(title)))
            else:
                body.append("<li>%s</li>" % html_mod.escape(title))
        body.append("</ul>")
    body.append("</div>")
    h1id = HeadingSlugger().slug("目录")
    html = simple_page("目录", "文档目录", '<h1 id="%s">目录</h1>\n<article class="prose">%s</article>' % (h1id, "".join(body)))
    (OUT / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(html, encoding="utf-8")


def build_404():
    html = simple_page("页面未找到", "404", '<h1 id="404">404</h1><article class="prose"><p>该页面不存在。</p></article>')
    (OUT / "404.html").write_text(html, encoding="utf-8")


def build_search_index(pages):
    entries = []
    for url, (node, title, body, toc, hide, h1id) in pages.items():
        text = re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        entries.append({"url": U(url), "title": title, "text": text[:6000]})
    (OUT / "assets" / "search-index.json").write_text(
        json.dumps(entries, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    build()
