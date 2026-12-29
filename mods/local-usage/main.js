import {View, div, image} from "gpui-kit";
import {h_flex, v_flex} from "gpui-base";
import {appHome, checking, exec, layout, notify, theme, window} from "herdr";

const providers = [["codex", "Codex"], ["claude", "Claude Code"]];
const usagePages = {
  codex: "https://chatgpt.com/codex/settings/usage",
  claude: "https://claude.ai/settings/usage",
};
const errors = {timeout:"時間切れ", missing:"CLI なし", empty:"枠情報なし", cli:"取得失敗"};
const pad = n => String(n).padStart(2, "0");
function clock(d) { return pad(d.getHours()) + ":" + pad(d.getMinutes()); }
function resetText(seconds) {
  if (!seconds) return "";
  const d = new Date(seconds * 1000);
  return (d.getMonth()+1) + "/" + d.getDate() + " " + clock(d);
}
function percent(n) {
  if (n > 0 && n < 1) return "<1%";
  if (n < 100 && n > 99) return ">99%";
  return Math.round(n) + "%";
}

export default class LocalUsage extends View {
  init(_, cx) {
    this.values = {};
    if (checking()) return;
    this.refresh(cx);
    cx.timer.every(180000, cx => {
      if (window()?.visible !== false) this.refresh(cx);
    });
  }

  refresh(cx) {
    if (this.pending || checking()) return;
    this.pending = providers.length;
    for (const [id] of providers) {
      cx.spawn(async cx => {
        let value;
        try {
          const r = await exec("/usr/bin/python3", ["-IB", appHome()+"/mods/local-usage/limits.py", id], {timeout:23000});
          value = JSON.parse(r.stdout);
        } catch { value = {error:"cli"}; }
        this.values[id] = value;
        this.pending--;
        if (!this.pending) this.updated = clock(new Date());
        cx.notify();
      });
    }
  }

  usageLink(t, id, name, compact) {
    return h_flex().id("usage-page-"+id).flex_none().items_center().h(20).px(4).rounded(4)
      .cursor_pointer().text_color(t.accent).hover(s => s.bg(t.hover).text_color(t.foreground))
      .tooltip(name+" の使用状況をブラウザで開く")
      .on_click((_, cx) => {
        cx.stop_propagation();
        cx.spawn(async () => {
          try {
            const result = await exec("/usr/bin/open", [usagePages[id]], {timeout: 5000});
            if (result.code === 0) return;
          } catch {}
          notify({title:name+" の使用状況を開けませんでした", body:usagePages[id], level:"error"});
        });
      })
      .child(compact ? "↗" : "使用状況 ↗");
  }

  meter(t, id, key, name, small, wide) {
    const data = this.values[id]?.[key];
    const left = data?.left;
    const color = left <= 10 ? t.blocked : left <= 25 ? t.ansi3 : t.accent;
    const reset = resetText(data?.reset);
    return h_flex().id(id+"-"+key).h(18).items_center().gap(small ? 2 : 6)
      .tooltip(name + (data ? "　残り " + percent(left) + (reset ? "　リセット " + reset : "") : "　取得できません"))
      .child(div().w(small ? 14 : key === "fable" ? 44 : 26).text_color(t.dim).child(small && key === "fable" ? "F" : name))
      .when(!small, el => el.child(div().flex_1().min_w(0).h(5).rounded(3).bg(t.border)
        .when(left > 0, bar => bar.child(div().h(5).rounded(3).bg(color).w(left+"%")))))
      .child(h_flex().justify_end().w(small ? 28 : 35).text_color(data ? t.foreground : t.dim).child(data ? percent(left) : "—"))
      .when(wide, el => el.child(h_flex().w(86).justify_end().text_color(t.dim).child(reset ? "↺ "+reset : "—")));
  }

  render(cx) {
    const t = theme();
    const width = layout()?.children?.find(n=>n.id==="sidebar")?.size?.px ?? 268;
    const small = width < 160, wide = width >= 245;
    const label = this.pending ? "更新中" : this.updated || "更新";
    return v_flex().size_full().border_t(1).border_color(t.border).px(small ? 2 : 16).pt(5).gap(4)
      .text_size(small ? 10 : 11).text_color(t.muted)
      .child(h_flex().id("usage-refresh").h(22).items_center().justify_between().cursor_pointer()
        .tooltip("このMacの利用残量を更新（3分ごとに自動更新）")
        .on_click((_, cx) => { this.refresh(cx); cx.notify(); })
        .hover(s => s.text_color(t.foreground))
        .child(div().font_medium().child(small ? "残り ↻" : "Usage · 残り"))
        .when(!small, el => el.child(div().child((wide && !this.pending ? "更新 " : "") + label + " ↻"))))
      .children(providers.map(([id,name]) => {
        const error = this.values[id]?.error;
        return v_flex().child(h_flex().items_center().gap(6).h(20)
          .child(image("icons/"+id+".svg").size(13).flex_none())
          .when(!small, el => el.child(div().font_medium().text_size(12).text_color(t.foreground).child(name)))
          .when(!!error && width >= 220, el => el.child(div().text_color(t.dim).child(errors[error])))
          .child(div().flex_1().min_w(0))
          .child(this.usageLink(t,id,name,width < 205 || (!!error && width < 260))))
          .child(this.meter(t,id,"short","5h",small,wide))
          .child(this.meter(t,id,"week","7d",small,wide))
          .when(!!this.values[id]?.fable, el => el.child(this.meter(t,id,"fable","Fable 7d",small,wide)));
      }));
  }
}
