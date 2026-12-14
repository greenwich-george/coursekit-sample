-- coursekit: table cells set alike.
--
-- A table cell normally holds plain text. But a value quoted from the course's
-- plan ({{< meta course.hand-in >}}) can arrive as a paragraph, which gives its
-- row extra space: a margin on the web, Word's "Body Text" spacing instead of
-- "Compact". A cell that holds a single paragraph is set as plain text, like
-- its neighbours, in every format.

local function plain_cell(cell)
  if #cell.contents == 1 and cell.contents[1].t == "Para" then
    cell.contents[1] = pandoc.Plain(cell.contents[1].content)
  end
  return cell
end

function Table(tbl)
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do
      for i, cell in ipairs(row.cells) do
        row.cells[i] = plain_cell(cell)
      end
    end
  end
  for _, row in ipairs(tbl.head.rows) do
    for i, cell in ipairs(row.cells) do
      row.cells[i] = plain_cell(cell)
    end
  end
  return tbl
end
