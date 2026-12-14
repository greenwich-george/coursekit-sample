-- coursekit: links between the course's pages, outside the web.
--
-- On the website, a link to another page of the course ([the brief](../assessment/brief.qmd))
-- goes to that page. In a PDF, Word or PowerPoint file it would point to a
-- .qmd source file, which no reader has: so there the link becomes its text,
-- which names the document ("the assessment brief"). Links within a document
-- (#sec-...) and to the web (https://...) are kept.

local function to_page(target)
  -- https:, mailto: and so on
  if target:match("^%a[%w+.-]*:") then
    return false
  end
  local path = target:gsub("#.*$", "")
  return path:match("%.qmd$") ~= nil
end

function Link(el)
  if quarto.doc.is_format("html") then -- the website and HTML slides
    return nil
  end
  if to_page(el.target) then
    return el.content
  end
end
