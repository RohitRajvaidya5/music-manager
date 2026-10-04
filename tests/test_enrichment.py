from music_manager.models.enrichment import EnrichmentResult


def test_enrichment_result_defaults_to_zero():
    result = EnrichmentResult()

    assert result.files_scanned == 0
    assert result.files_with_changes == 0
    assert result.files_updated == 0
    assert result.files_skipped == 0
    assert result.total_changes == 0
