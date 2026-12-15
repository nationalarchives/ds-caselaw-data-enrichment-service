import lxml.etree
import pytest

from enrichment.replacer.make_replacements import (
    _remove_old_enrichment_references,
    split_text_by_closing_header_tag,
)


class TestSplitTextByClosingHeaderTag:
    @pytest.mark.parametrize("closing_header_tag", ["</header>", "<header/>"])
    def test_split_text_by_closing_header_tag(self, closing_header_tag):
        file_content = f"ABC{closing_header_tag}DEF"
        assert split_text_by_closing_header_tag(file_content) == (
            "ABC",
            closing_header_tag,
            "DEF",
        )

    @pytest.mark.parametrize("invalid_closing_header_tag", ["</foo>", "<foo/>"])
    def test_no_split(self, invalid_closing_header_tag):
        file_content = f"ABC{invalid_closing_header_tag}DEF"
        assert split_text_by_closing_header_tag(file_content) == ("", "", file_content)


class TestRemoveOldEnrichmentReferences:
    def test_remove_nested_legislation_references(self):
        tidy_output = _remove_old_enrichment_references(
            """
            <xml xmlns='http://docs.oasis-open.org/legaldocml/ns/akn/3.0' xmlns:uk="https://caselaw.nationalarchives.gov.uk/akn">
                <a><e><ref uk:origin="TNA"><ref uk:origin="TNA"><b>AAA</b></ref><c/></ref>D</e></a>
            </xml>""",
        )

        assert "<a><e><b>AAA</b><c/>D</e></a>" in tidy_output

    def test_dont_delete_not_TNA_ref_tags(self):
        assert "not-TNA" in _remove_old_enrichment_references(
            """<xml xmlns='http://docs.oasis-open.org/legaldocml/ns/akn/3.0' xmlns:uk="https://caselaw.nationalarchives.gov.uk/akn">
            <ref uk:origin="not-TNA"></ref>
            </xml>""",
        )

    def test_delete_no_origin_ref_tags(self):
        assert "ref" not in _remove_old_enrichment_references(
            """<xml xmlns='http://docs.oasis-open.org/legaldocml/ns/akn/3.0' xmlns:uk="https://caselaw.nationalarchives.gov.uk/akn">
            <ref></ref>
            </xml>""",
        )


class TestRemoveOldEnrichmentReferencesPreservesWhitespace:
    NAMESPACES = "xmlns='http://docs.oasis-open.org/legaldocml/ns/akn/3.0' xmlns:uk=\"https://caselaw.nationalarchives.gov.uk/akn\""

    @pytest.mark.parametrize(
        "fragment",
        [
            "<p>foo<span> </span>bar</p>",
            "<p>foo<span> x</span>bar</p>",
            "<p>foo<span>x </span>bar</p>",
            "<p><span>a</span><span> </span><span>b</span></p>",
            '<p>a <ref uk:origin="TNA">b</ref> <span> </span>c</p>',
        ],
    )
    def test_whitespace_around_and_inside_spans_is_preserved(self, fragment):
        document = f"<doc {self.NAMESPACES}>{fragment}</doc>"

        output = _remove_old_enrichment_references(document)

        def text_of(xml: str) -> str:
            return "".join(lxml.etree.fromstring(xml.encode("utf-8")).itertext())

        assert text_of(output) == text_of(document)
