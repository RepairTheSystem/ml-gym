import React, { useId, useLayoutEffect, useRef } from "react"
import { Compartment, EditorState } from "@codemirror/state"
import {
  EditorView, highlightActiveLine, highlightActiveLineGutter, keymap, lineNumbers,
} from "@codemirror/view"
import {
  defaultKeymap, history, historyKeymap, indentWithTab, temporarilySetTabFocusMode,
} from "@codemirror/commands"
import {
  bracketMatching, HighlightStyle, indentOnInput, indentUnit, syntaxHighlighting,
} from "@codemirror/language"
import { pythonLanguage } from "@codemirror/lang-python"
import { sql, SQLite } from "@codemirror/lang-sql"
import { tags } from "@lezer/highlight"
import "./editor.css"

const colors = HighlightStyle.define([
  { tag: tags.keyword, color: "#d3a5ff" },
  { tag: [tags.number, tags.bool, tags.null], color: "#ffc488" },
  { tag: tags.string, color: "#9ee6bf" },
  { tag: tags.comment, color: "#97abc5", fontStyle: "italic" },
  { tag: tags.operator, color: "#fc9eb9" },
  { tag: [tags.function(tags.variableName), tags.function(tags.propertyName)], color: "#84ceff" },
  { tag: [tags.className, tags.propertyName], color: "#81e5df" },
  { tag: tags.invalid, textDecoration: "underline wavy #ff93a1" },
])

function access(locked) {
  return [
    EditorState.readOnly.of(locked),
    EditorView.editable.of(!locked),
    EditorView.contentAttributes.of({ "aria-readonly": String(locked), tabindex: "0" }),
  ]
}

export default function Editor({ value, onChange, onRun, onCheck, readOnly = false, language = "python" }) {
  const host = useRef(null)
  const current = useRef(null)
  const callbacks = useRef(null)
  const helpId = useId()

  useLayoutEffect(() => {
    callbacks.current = { onChange, onRun, onCheck }
  })

  useLayoutEffect(() => {
    const mode = new Compartment()
    const action = name => view => {
      if (!view.state.readOnly) callbacks.current[name]?.()
      return true
    }
    const extensions = [
      language === "sql" ? sql({dialect:SQLite}) : pythonLanguage, indentUnit.of("    "), EditorState.tabSize.of(4),
      indentOnInput(), bracketMatching(), history(),
      lineNumbers(), highlightActiveLine(), highlightActiveLineGutter(),
      EditorView.theme({}, { dark: true }),
      syntaxHighlighting(colors),
      EditorView.contentAttributes.of({
        "aria-label": language === "sql" ? "Редактор SQL" : "Редактор кода Python",
        "aria-describedby": helpId,
        "aria-multiline": "true",
        spellcheck: "false",
        autocapitalize: "off",
        autocorrect: "off",
      }),
      keymap.of([
        { key: "Mod-Enter", run: action("onRun"), shift: action("onCheck") },
        { key: "Escape", run: temporarilySetTabFocusMode },
        indentWithTab, ...defaultKeymap, ...historyKeymap,
      ]),
      EditorView.updateListener.of(update => {
        if (update.docChanged) callbacks.current.onChange?.(update.state.doc.toString())
      }),
    ]
    const stateFor = (doc, locked) => EditorState.create({
      doc, extensions: [extensions, mode.of(access(locked))],
    })
    const view = new EditorView({ parent: host.current, state: stateFor(value, readOnly) })
    current.current = { view, mode, stateFor }
    return () => {
      current.current = null
      view.destroy()
    }
  }, [helpId, language])

  useLayoutEffect(() => {
    const { view, mode, stateFor } = current.current
    if (view.state.doc.toString() !== value.replace(/\r\n?/g, "\n")) {
      // A draft restore or reset must not carry undo history across exercises.
      view.setState(stateFor(value, readOnly))
      view.scrollDOM.scrollTo(0, 0)
    } else if (view.state.readOnly !== readOnly) {
      view.dispatch({ effects: mode.reconfigure(access(readOnly)) })
    }
  }, [value, readOnly])

  return (
    <div className="gym-code">
      <span id={helpId} hidden>
        {readOnly ? "Только чтение." :
          "Ctrl или Command с Enter запускает пример. Добавь Shift для проверки. " +
          "Tab увеличивает отступ, Shift с Tab уменьшает. Для выхода нажми Escape, затем Tab."}
      </span>
      <div ref={host} />
    </div>
  )
}
