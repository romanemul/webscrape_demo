class ScrapeModule:
    def process(self, parsed_data):
        raise NotImplementedError


class CommentsModule(ScrapeModule):
    def process(self, parsed_data):
        comments_raw = parsed_data.get("comments")
        return {
            "total": len(comments_raw),
            "list": comments_raw
        }

class DocumentsModule(ScrapeModule):
    def process(self, parsed_data):
        docs = parsed_data.get("documents") or []
        return {
            "count": len(docs),
            "documents": docs
        }
