// Stable per-character keys for ::persistent tables.
// Most characters have no script label, and fullName changes whenever we rename someone, so neither is a usable key.
// CharacterRecord.label is writable and Medieval II keeps labels in the save, so an unlabelled record is given
// "ss63_<n>" the first time we need a key for it. The counter lives in ::persistent.labels.next.

function P() {
    return require("ss63.util").saved("labels", { next = 1 })
}

// Returns the record's label, assigning a fresh "ss63_<n>" if it has none. Returns "" if the label cannot be set.
function ensureLabel(rec) {
    if (rec == null)
        return ""
    let cur = rec.label ?? ""
    if (cur != "")
        return cur
    let st = P()
    let l = $"ss63_{st.next}"
    st.next++
    try {
        rec.label = l
    }
    catch (err) {
        println($"ss63 labels: could not set label: {err}")
        return ""
    }
    return (rec.label ?? "") == l ? l : ""
}

return { ensureLabel }
