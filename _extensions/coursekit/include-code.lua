-- Code from a real file, so the documents always show the code students run:
--
--   ```{.python include="materials/roots.py" snippet="bisect"}
--   ```
--
-- The block's text is replaced by the part of the file between two marker
-- comments, in the file's own comment syntax (the convention of mdBook):
--
--   # ANCHOR: bisect
--   def bisect(f, a, b, tol):
--       ...
--   # ANCHOR_END: bisect
--
-- Without `snippet`, the whole file. Marker lines are never shown, so parts
-- may overlap or nest. `lines="9-29"` still works, but a marked part survives
-- edits to the file and a line range does not. The path is relative to the
-- document. No format would show the file's name above the code, so name the
-- file in the text before it.
local function is_marker(line)
  return line:match("ANCHOR:%s*[%w_%-]+%s*$") or line:match("ANCHOR_END:%s*[%w_%-]+%s*$")
end

function CodeBlock(block)
  local path = block.attributes["include"]
  if not path then
    return nil
  end
  local dir = pandoc.path.directory(quarto.doc.input_file)
  local file = io.open(pandoc.path.join({ dir, path }), "r")
  if not file then
    error("include-code: cannot open " .. path)
  end
  local lines = {}
  for line in file:lines() do
    table.insert(lines, line)
  end
  file:close()

  local first, last = 1, #lines
  local snippet = block.attributes["snippet"]
  local range = block.attributes["lines"]
  if snippet then
    first, last = nil, nil
    for i, line in ipairs(lines) do
      if line:match("ANCHOR:%s*" .. snippet:gsub("%-", "%%-") .. "%s*$") then
        first = i + 1
      elseif first and line:match("ANCHOR_END:%s*" .. snippet:gsub("%-", "%%-") .. "%s*$") then
        last = i - 1
        break
      end
    end
    if not (first and last) then
      error("include-code: no part marked " .. snippet .. " in " .. path)
    end
  elseif range then
    first, last = range:match("^(%d+)%-(%d+)$")
    first, last = tonumber(first), tonumber(last)
    if not (first and last) or last > #lines then
      error("include-code: lines " .. range .. " are not in " .. path)
    end
  end

  local shown = {}
  for i = first, last do
    if not is_marker(lines[i]) then
      table.insert(shown, lines[i])
    end
  end
  block.text = table.concat(shown, "\n")
  block.attributes["include"] = nil
  block.attributes["snippet"] = nil
  block.attributes["lines"] = nil
  return block
end
