-- Slides only (reveal.js, PowerPoint, Beamer): warn, at build time rather
-- than when someone opens the file, about what breaks a slide. It changes
-- nothing. It warns when:
--   - a code block is too long or too wide to fit on a slide;
--   - a table has a caption: PowerPoint drops a numbered one entirely, and
--     squeezes the slide of an unnumbered one;
--   - a table holds maths: PowerPoint cannot open the file;
--   - a slide has more than two columns: PowerPoint drops the third;
--   - a slide has text beside its columns: PowerPoint splits it in three;
--   - a slide has text after a table: PowerPoint moves it to a slide of its own;
--   - a slide numbers an exercise, equation or figure: numbers belong to the
--     notes (the slides, a separate document, would count from 1 again).
--
-- The limits can be set in a document's front matter or in _quarto.yml:
--   slides-code-max-lines: 9
--   slides-code-max-width: 45
-- (what PowerPoint holds under a title, its code being at the text's size)

local SLIDES = { "revealjs", "pptx", "beamer" }

local function is_slides()
  for _, f in ipairs(SLIDES) do
    if quarto.doc.is_format(f) then
      return true
    end
  end
  return false
end

if not is_slides() then
  return {}
end

function Pandoc(doc)
  local max_lines = tonumber(pandoc.utils.stringify(doc.meta["slides-code-max-lines"] or "9"))
  local max_width = tonumber(pandoc.utils.stringify(doc.meta["slides-code-max-width"] or "45"))
  local file = quarto.doc.input_file:match("[^/\\]+$")
  -- columns must be a slide's whole content (speaker notes, and the blocks
  -- Quarto adds itself, aside)
  local function quartos_own(b)
    if b.t ~= "Div" then
      return false
    end
    for _, c in ipairs(b.classes) do
      if c == "notes" or c == "hidden" or c:match("^quarto%-") then
        return true
      end
    end
    return false
  end
  local title, blocks, has_columns, after_table = "", 0, false, false
  local function check_slide()
    if has_columns and blocks > 1 then
      quarto.log.warning(
        file
          .. ': slide "'
          .. title
          .. '" has text beside its '
          .. "columns, which PowerPoint splits onto slides of their own"
      )
    end
  end
  for _, b in ipairs(doc.blocks) do
    if b.t == "Header" and b.level <= 2 then -- a new slide (slide-level: 2)
      check_slide()
      title, blocks, has_columns, after_table = pandoc.utils.stringify(b), 0, false, false
    elseif not quartos_own(b) then
      blocks = blocks + 1
      if after_table then
        quarto.log.warning(
          file
            .. ': slide "'
            .. title
            .. '" has text after a table, '
            .. "which PowerPoint moves to a slide of its own; put it before the table"
        )
        after_table = false
      end
      if b.t == "Table" then
        after_table = true
      end
      if b.t == "Div" and b.classes:includes("columns") then
        has_columns = true
      end
    end
  end
  check_slide()
  doc:walk({
    CodeBlock = function(block)
      local lines, widest = 0, 0
      for line in (block.text .. "\n"):gmatch("(.-)\n") do
        lines = lines + 1
        widest = math.max(widest, utf8.len(line) or #line)
      end
      local problems = {}
      if lines > max_lines then
        table.insert(problems, lines .. " lines (at most " .. max_lines .. ")")
      end
      if widest > max_width then
        table.insert(
          problems,
          "a line of " .. widest .. " characters (at most " .. max_width .. ")"
        )
      end
      if #problems > 0 then
        local first = block.text:match("^[^\n]*"):sub(1, 40)
        quarto.log.warning(
          file .. ": code too big for a slide, " .. table.concat(problems, " and ") .. ": " .. first
        )
      end
    end,
    -- an equation's label is still text after its maths here: {#eq-...}
    Para = function(para)
      for _, el in ipairs(para.content) do
        local label = el.t == "Str" and el.text:match("^{#(eq%-[^}]+)}")
        if label then
          quarto.log.warning(
            file
              .. ": a slide numbers an equation ("
              .. label
              .. "); numbers belong to the notes, so leave its label off"
          )
        end
      end
    end,
    Div = function(div)
      if div.classes:includes("columns") then
        local n = 0
        for _, b in ipairs(div.content) do
          if b.t == "Div" and b.classes:includes("column") then
            n = n + 1
          end
        end
        if n > 2 then
          quarto.log.warning(
            file
              .. ": a slide has "
              .. n
              .. " columns; "
              .. "PowerPoint keeps only the first two, so use two at most"
          )
        end
      end
    end,
    Table = function(tbl)
      local first = pandoc.utils.stringify(tbl.head):sub(1, 40)
      -- a caption without a label: PowerPoint keeps the table, but squeezes
      -- the slide into a layout for a caption
      if #tbl.caption.long > 0 then
        quarto.log.warning(
          file
            .. ": a table on a slide has a caption, "
            .. "which PowerPoint moves to a caption layout: "
            .. first
        )
      end
      local has_math = false
      tbl:walk({
        Math = function()
          has_math = true
        end,
      })
      if has_math then
        quarto.log.warning(
          file
            .. ": a table on a slide holds maths, "
            .. "which makes the PowerPoint file unreadable: "
            .. first
        )
      end
    end,
  })
  return nil
end

-- A table with a caption and a label is a numbered float by the time this
-- filter runs.
function FloatRefTarget(float)
  local file = quarto.doc.input_file:match("[^/\\]+$")
  if float.type == "Table" then
    quarto.log.warning(
      file
        .. ": a table on a slide has a caption ("
        .. (float.identifier or "")
        .. "), which PowerPoint drops with the table"
    )
  else
    quarto.log.warning(
      file
        .. ": a slide numbers a "
        .. string.lower(float.type or "float")
        .. " ("
        .. (float.identifier or "")
        .. "); numbers belong to the notes, so leave its label off"
    )
  end
end

-- An exercise (or other theorem-like block) with a label is numbered
function Theorem(thm)
  local file = quarto.doc.input_file:match("[^/\\]+$")
  quarto.log.warning(
    file
      .. ": a slide numbers an exercise ("
      .. (thm.identifier or "")
      .. "); numbers belong to the notes, so leave its label off and name it by its title"
  )
end
