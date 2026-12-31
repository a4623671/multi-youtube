# 監看牆

在同一個網頁同時看多個 YouTube 影片、直播或頻道，適用 Linux 和 Windows 的 Chrome。

- 8 種版型（2×2、2×3、3×3、1 大 5 小等），全螢幕無縫拼接，線寬 0 到 24px
- 畫面可選完整、等比例放大、填滿
- 按 1 到 9 切換哪一格有聲音

按頁面上的「?」看完整說明和快速鍵。

## 在自己的電腦開

直接點開 `index.html` 會讓 YouTube 顯示錯誤 153，請改用：

- Linux：`python3 serve.py`
- Windows：`py serve.py`

這樣開還可以直接貼 `@帳號`，不必另外找頻道 ID。
