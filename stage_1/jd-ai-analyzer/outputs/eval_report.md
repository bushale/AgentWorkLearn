# JD Prompt Evaluation Report

- Generated at: 2026-07-09 17:12:13
- Mode: mock
- Sample count: 20
- Prompt versions: v1_basic, v2_rules, v3_few_shot

## Metrics

| Prompt | JSON 合法率 | Schema 通过率 | agent_related 准确率 | rag_related 准确率 | job_type 准确率 | 综合分 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v1_basic | 100% | 55% | 55% | 55% | 55% | 55% |
| v2_rules | 100% | 100% | 95% | 90% | 100% | 96% |
| v3_few_shot | 100% | 100% | 100% | 100% | 100% | 100% |

## Typical Failures

- v1_basic/jd_001: expected={'job_type': '实习', 'agent_related': True, 'rag_related': True}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_003: expected={'job_type': '实习', 'agent_related': False, 'rag_related': True}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_004: expected={'job_type': '实习', 'agent_related': True, 'rag_related': False}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_006: expected={'job_type': '校招', 'agent_related': False, 'rag_related': False}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_010: expected={'job_type': '校招', 'agent_related': False, 'rag_related': False}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_012: expected={'job_type': '校招', 'agent_related': True, 'rag_related': True}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_014: expected={'job_type': '实习', 'agent_related': True, 'rag_related': False}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))
- v1_basic/jd_017: expected={'job_type': '实习', 'agent_related': False, 'rag_related': False}, got={'job_type': None, 'agent_related': None, 'rag_related': None}, error=1 validation error for JDAnalysis
difficulty
  unexpected value; permitted: 'low', 'medium', 'high', 'unknown' (type=value_error.const; given=中等; permitted=('low', 'medium', 'high', 'unknown'))

## Final Choice

当前选择 `v3_few_shot`。它的综合分最高；若分数相同，优先选择 few-shot 版本，因为示例能减少枚举值漂移、布尔字段误判和数组字段格式错误。

## Next Prompt Improvements

- 增加更多负例：搜索推荐里的“召回”不一定是 RAG。
- 增加产品/平台类 JD 示例，避免只依赖工程关键词。
- 对 required_skills 与 preferred_skills 加更细的拆分规则。

> Note: This report was generated with `--mock` for offline learning. Run without `--mock` to evaluate the real LLM provider configured in `.env`.
