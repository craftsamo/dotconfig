"""The words of the web3 approval cards: each template in English, the key, and in Japanese for somebody who
knows nothing of trading (docs/web3.md "Approval"). Standard library only: the engine's card builders and
the plugins both load it.

A builder calls its ``Words`` with the English text of one piece of a card; what is inserted into it (amounts,
addresses, tickers, ids, names, memos) is never translated. A template kept in a table is marked with ``mark``,
so that the test of the table finds it.
"""

from __future__ import annotations

LANGUAGES = ("en", "ja")
DEFAULT = "en"

JAPANESE = {
    # the network and the first line
    "MAINNET": "本番",
    "MAINNET ": "本番 ",
    "mainnet": "本番",
    "testnet": "テストネット",
    "Order": "注文",
    "Close": "決済",
    "TP/SL": "自動で閉じる値段",
    "Modify": "注文の変更",
    "Cancel": "注文の取り消し",
    "Leverage": "レバレッジ",
    "Margin": "証拠金",
    "Withdraw": "出金",
    "Send": "送金",
    "Move": "口座内の移動",
    "Mandate": "自動売買の許可",
    # what the user decides on
    "⚠️ Can add exposure": "⚠️ 値動きで減ることのあるお金が増えます",
    "⚠️ adds exposure": "⚠️ 新しい売買",
    "✅ Can only lower exposure": "✅ 値動きの影響を減らすだけです",
    "✅ reduce only": "✅ 減らすだけ",
    "✅ Stays in your Hermes wallets": "✅ 自分の財布の中で動かします",
    "✅ to own wallet": "✅ 自分の財布へ",
    "🚨 Funds LEAVE your Hermes wallets": "🚨 自分の財布から外へ出ます",
    "🚨 funds leave": "🚨 外へ出ます",
    "🚨 Orders inside it skip the card": "🚨 この範囲の注文は、カードなしで出ます",
    "🚨 orders without a card": "🚨 カードなしの注文",
    # who and what, on every card
    "Quote: {id} · expires {time}": "見積もり: {id} · {time} まで有効",
    "Quote {id}": "見積もり {id}",
    "--- From ---": "--- 送り元 ---",
    "--- To ---": "--- 送り先 ---",
    "--- Account ---": "--- 口座 ---",
    "From {account}: {address}": "送り元 {account}: {address}",
    "Account {account}: {address}": "口座 {account}: {address}",
    "To (own): {address}": "送り先（自分）: {address}",
    "To (watch-only): {address}": "送り先（見るだけ）: {address}",
    "To (external): {address}": "送り先（外部）: {address}",
    "Type: Your own": "種類: 自分の財布",
    "Type: Watch-only (external)": "種類: 見るだけの財布（外部）",
    "Type: External": "種類: 外部",
    "Project: {project}": "プロジェクト: {project}",
    "Name: {name}": "名前: {name}",
    "Address: {address}": "アドレス: {address}",
    "Address #{index}: {address}": "アドレス #{index}: {address}",
    "Address (key): {address}": "アドレス（鍵）: {address}",
    "Memo: {memo}": "メモ: {memo}",
    # an order, a close, TP/SL
    "Buy: {order}": "買い: {order}",
    "Sell: {order}": "売り: {order}",
    "Buy (reduce-only): {order}": "買い（減らすだけ）: {order}",
    "Sell (reduce-only): {order}": "売り（減らすだけ）: {order}",
    "Close: {order}": "閉じる: {order}",
    "Buy {order}": "買い {order}",
    "Sell {order}": "売り {order}",
    "Buy (reduce-only) {order}": "買い（減らすだけ） {order}",
    "Sell (reduce-only) {order}": "売り（減らすだけ） {order}",
    "Close {order}": "閉じる {order}",
    "{size} {market} {venue} · {how}": "{size} {market}（{venue} · {how}）",
    "perp": "先物",
    "spot": "現物",
    "market": "いまの値段で",
    "limit": "値段を指定",
    "market, worst {price}": "いまの値段（最悪 {price}）",
    "limit {price} {tif}": "値段 {price} · {tif}",
    "Gtc": "出したまま待つ",
    "Ioc": "すぐ約定しない分は取り消し",
    "Alo": "待つ注文だけ",
    "Price: worst {price}": "値段: 最悪でも {price}",
    "Price: {price} {tif}": "値段: {price}（{tif}）",
    # an order that goes out at the trigger, which a jump past its bound leaves unfilled: never "closes"
    "TP: trigger {trigger} → worst {worst}": "利益の確定: {trigger} になったら閉じる注文を出す（{worst} より悪いと不成立）",
    "SL: trigger {trigger} → worst {worst}": "損切り: {trigger} になったら閉じる注文を出す（{worst} より悪いと不成立）",
    "TP {trigger}→{worst}": "利益確定 {trigger}→{worst}",
    "SL {trigger}→{worst}": "損切り {trigger}→{worst}",
    "Value: ≈ {notional} USDC": "金額: 約 {notional} USDC",
    "Position now: {held}": "いま持っている量: {held}",
    " · leverage {value}x cross": " · レバレッジ {value} 倍（全体で共有）",
    " · leverage {value}x isolated": " · レバレッジ {value} 倍（この取引だけ）",
    "Position: {held} {market} perp (the legs cover all of it)": "持っている量: {held} {market}（先物・全部が対象）",
    "{market} perp position {held} (all of it)": "{market}（先物）の持っている量 {held}（全部）",
    # cancel, modify, leverage, margin
    "Order: {oid}": "注文番号: {oid}",
    "Was: buy {size} {market} at {price}": "内容: 買い {size} {market}（値段 {price}）",
    "Was: sell {size} {market} at {price}": "内容: 売り {size} {market}（値段 {price}）",
    "Order {oid} · buy {size} {market} at {price}": "注文 {oid} · 買い {size} {market}（値段 {price}）",
    "Order {oid} · sell {size} {market} at {price}": "注文 {oid} · 売り {size} {market}（値段 {price}）",
    "Order: {oid} · buy {market}": "注文番号: {oid} · 買い {market}",
    "Order: {oid} · sell {market}": "注文番号: {oid} · 売り {market}",
    "Order {oid} · buy {market}": "注文 {oid} · 買い {market}",
    "Order {oid} · sell {market}": "注文 {oid} · 売り {market}",
    "Price: {old} → {new}": "値段: {old} → {new}",
    "Size: {old} → {new}": "量: {old} → {new}",
    "Price {old_price} → {price} · size {old_size} → {size}": "値段 {old_price} → {price} · 量 {old_size} → {size}",
    "Market: {market} perp": "対象: {market}（先物）",
    "Leverage: {old} → {new}": "レバレッジ: {old} → {new}",
    "{market} perp {old} → {new}": "{market}（先物） {old} → {new}",
    "{value}x cross": "{value} 倍（全体で共有）",
    "{value}x isolated": "{value} 倍（この取引だけ）",
    "unknown": "不明",
    "Add: {amount} USDC isolated margin on {market} perp": "追加: {amount} USDC を {market}（先物）の証拠金へ",
    "Remove: {amount} USDC isolated margin on {market} perp": "引き出し: {amount} USDC を {market}（先物）の証拠金から",
    # a mandate
    "Markets: {markets} (perps)": "対象: {markets}（先物）",
    "Per order: up to {amount} USDC": "1 回の注文: {amount} USDC まで",
    "Held in total: up to {amount} USDC": "合計で持てる額: {amount} USDC まで",
    "Stops opening below: {amount} USDC (the account holds {held} now)":
        "止まる残高: {amount} USDC を割ったとき（いま {held}）",
    "Leverage: up to {leverage}x · at most {count} orders an hour":
        "レバレッジ: {leverage} 倍まで · 注文は 1 時間に {count} 回まで",
    "Until: {until} ({days} day)": "期限: {until}（{days} 日間）",
    "Until: {until} ({days} days)": "期限: {until}（{days} 日間）",
    "Purpose: {purpose}": "目的: {purpose}",
    "Replaces: {id}": "前の許可 {id} と入れ替えます",
    "Perps: {markets}": "先物: {markets}",
    "Order ≤{order} · total ≤{total} USDC · ≤{leverage}x · {count}/h{stops}":
        "1 回 ≤{order} · 合計 ≤{total} USDC · {leverage} 倍まで · 毎時 {count} 回{stops}",
    " · stops <{amount}": " · 残高 {amount} 未満で停止",
    "Until {until}": "期限 {until}",
    "Replaces {id}": "前の許可 {id} と入れ替え",
    # Hyperliquid's moves of funds
    "unified": "共通",
    "Amount: {amount} USDC {balance} → {chain} (Circle CCTP)":
        "金額: {amount} USDC（{balance}の残高）\n行き先: {chain}（Circle CCTP）",
    "Arrives: about {arrives} USDC within a minute": "届く額: 約 {arrives} USDC（1 分ほど）",
    "Fee: {fee} Circle (from amount) · ≈{venue} venue (beside)": "手数料: {fee}（金額から）+ 約 {venue}（別に）",
    "{amount} USDC {balance} → {chain}": "{amount} USDC（{balance}の残高）→ {chain}",
    "Arrives ≈{arrives} · fees {fee} + ≈{venue}": "届く額 約 {arrives} · 手数料 {fee} + 約 {venue}",
    "USDC (perp)": "USDC（先物の残高）",
    "{token} (spot, {token_id})": "{token}（現物 · {token_id}）",
    "Amount: {amount} {what}": "金額: {amount} {what}",
    " from the unified balance": "\n共通の残高から送ります",
    "Credited to: their spot balance": "入る先: 相手の現物の残高",
    "Credited to: their perp balance": "入る先: 相手の先物の残高",
    "Arrives: about {arrives} USDC": "届く額: 約 {arrives} USDC",
    "Fee: {fee} USDC from the amount opens their account": "手数料: {fee} USDC（金額から）\n相手の口座を開くためです",
    "Fee: {fee} USDC more, from the {balance} balance, opens their account":
        "手数料: 別に {fee} USDC（{balance}の残高から）\n相手の口座を開くためです",
    " ({arrives} arrives)": "（{arrives} 届く）",
    " +{fee} USDC fee": " + 手数料 {fee} USDC",
    "Unified → their spot": "共通の残高 → 相手の現物",
    "Unified → their perp": "共通の残高 → 相手の先物",
    "Move: {amount} USDC spot → perp (same account)": "移動: {amount} USDC 現物 → 先物（同じ口座内）",
    "Move: {amount} USDC perp → spot (same account)": "移動: {amount} USDC 先物 → 現物（同じ口座内）",
    "{amount} USDC spot → perp (same account)": "{amount} USDC 現物 → 先物（同じ口座内）",
    "{amount} USDC perp → spot (same account)": "{amount} USDC 先物 → 現物（同じ口座内）",
    # a wallet's transfer
    "Chain: {chain}({net})": "チェーン: {chain}（{net}）",
    "Send: {what}": "送る: {what}",
    "{count}NFT{token} of \"{symbol}\" ({standard})": "{count}\"{symbol}\" の NFT{token}（{standard}）",
    "{amount} \"{symbol}\" token": "{amount} \"{symbol}\" トークン",
    " (≈ ${usd:,.2f})": "（約 ${usd:,.2f}）",
    "Mint: {address}": "ミント: {address}",
    "Collection: {address}": "コレクション: {address}",
    "Token: {address}": "トークン: {address}",
    "Token ID: {id}": "トークン番号: {id}",
    "Fee: up to {fee} {symbol}": "手数料: 最大 {fee} {symbol}",
    "{net}Send {what} on {chain}": "{net}送る {what}（{chain}）",
    "{net}Send {count}NFT{token} on {chain}": "{net}送る {count}NFT{token}（{chain}）",
    "Fee ≤ {fee} {symbol} · {id}": "手数料 最大 {fee} {symbol} · {id}",
    # revoking an approval
    "Revoke: the approval to spend \"{symbol}\" token ({current})":
        "取り消し: \"{symbol}\" を使う許可\n許可している量: {current}",
    "Revoke: the operator approval for {current}": "取り消し: 代わりに動かせる許可\n対象: {current}",
    "Revoke: the delegate of the \"{symbol}\" token account ({current})":
        "取り消し: \"{symbol}\" の代理人の指定\n{current}",
    "unlimited": "無制限",
    "every NFT of the collection": "コレクションの NFT すべて",
    "{left} left to move": "残り {left} まで動かせます",
    "--- Owner ---": "--- 持ち主 ---",
    "--- Spender ---": "--- 使える相手 ---",
    "--- Operator ---": "--- 動かせる相手 ---",
    "--- Delegate ---": "--- 代理の相手 ---",
    "Type: Watch-only": "種類: 見るだけの財布",
    "{net}Revoke an approval on {chain}": "{net}許可の取り消し（{chain}）",
    "Owner {account}: {address}": "持ち主 {account}: {address}",
    "Spender: {address}": "使える相手: {address}",
    "Operator: {address}": "動かせる相手: {address}",
    "Delegate: {address}": "代理の相手: {address}",
    # a deposit into Hyperliquid
    "Step 1/2: let Circle CCTP take exactly {amount} USDC; nothing moves yet":
        "手順 1/2: Circle に {amount} USDC だけ許可\nまだお金は動きません",
    "Step 2/2: burn; Circle CCTP mints on HyperEVM, credits the account":
        "手順 2/2: 送ります（Circle CCTP）\nHyperliquid の口座に入ります",
    "Deposit: {amount} USDC from {chain}({net}) to Hyperliquid {network} {dex}":
        "入金: {amount} USDC · {chain}（{net}）から\nHyperliquid {network}（{dex}）へ",
    "Circle fee ≤ {fee} USDC{opening} (≥ {arrives} arrives) · gas ≤ {gas} {symbol}":
        "Circle の手数料: 最大 {fee} USDC{opening}\n届く額: {arrives} 以上\nネットワーク手数料: 最大 {gas} {symbol}",
    " + {fee} new account": " + 新しい口座 {fee}",
    "--- To (Hyperliquid account) ---": "--- 送り先（Hyperliquid の口座） ---",
    "{net}Deposit {amount} USDC {chain} → Hyperliquid {dex}": "{net}入金 {amount} USDC {chain}→Hyperliquid {dex}",
    "1/2 approve exactly": "1/2 許可だけ",
    "2/2 burn": "2/2 送る",
    "Step {step} · fee ≤ {fee}{opening} · ≥ {arrives} arrives":
        "手順 {step} · 手数料 最大 {fee}{opening} · {arrives} 以上届く",
    " +{fee} new acct": " +新口座 {fee}",
    "Gas ≤ {fee} {symbol} · {id}": "ネットワーク手数料 最大 {fee} {symbol} · {id}",
    # a new wallet
    "Create: a new Hermes wallet (seed phrase)": "作成: 新しい Hermes の財布（復元フレーズ）",
    "Type: {type} · exposure {exposure} (no launch receives it)":
        "種類: {type} · 公開範囲 {exposure}\n（起動するプログラムには渡しません）",
    "Seed: {words} words, made after approval; kept only in the Keychain, never shown":
        "復元フレーズ: {words} 語（承認のあとで作成）\nキーチェーンだけに保存し、表示しません",
    "Comment: {purpose}": "コメント: {purpose}",
    "  + {tail} · EVM#0 and SOL#0 addresses": "  + {tail} · EVM#0 と SOL#0 のアドレス",
    "{words} words · created {today} by {creator}": "{words} 語 · {today} に {creator} が作成",
    "Create Hermes wallet {name} in {project}": "Hermes の財布を作成: {name}（{project}）",
    "{type}, {words} words, exposure {exposure}; the seed is never shown":
        "{type} · {words} 語 · 公開範囲 {exposure} · フレーズは表示しません",
}


def mark(template: str) -> str:
    """A template a table holds, given to ``Words`` later."""
    return template


class Words:
    """A card's words in one language; anything but Japanese is English."""

    def __init__(self, language=None):
        self.language = language if language in LANGUAGES else DEFAULT

    def __call__(self, template: str, /, **values) -> str:
        if self.language == "ja":
            template = JAPANESE.get(template, template)
        return template.format(**values)


ENGLISH = Words(DEFAULT)
