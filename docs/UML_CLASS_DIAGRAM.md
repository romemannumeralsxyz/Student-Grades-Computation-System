# UML Class Diagram

Paste the block below into https://mermaid.live (or any Mermaid viewer) to
export it as an image for submission.

```mermaid
classDiagram
    direction LR

    class GradeError {
        <<exception>>
    }
    class ScoreError {
        +message
        +kind
    }
    class ConfigurationError
    GradeError <|-- ScoreError
    GradeError <|-- ConfigurationError

    class Assessment {
        -_code
        -_label
        -_score
        +score : Decimal  (property, validated)
        +parse_score(raw)$ Decimal
    }
    class ExaminationScore {
        +PARTS : ST1 30%, ST2 30%, TE 40%
        +combined() Decimal
    }
    ExaminationScore o-- "3" Assessment

    class Transmuter {
        <<parent>>
        +transmute(initial)
    }
    class AdjustedTransmuter {
        +transmute(initial)
    }
    class ZeroBasedTransmuter {
        +transmute(initial)
    }
    Transmuter <|-- AdjustedTransmuter
    Transmuter <|-- ZeroBasedTransmuter

    class GradeCalculator {
        <<parent>>
        #WEIGHTS
        -_transmuter
        +weights (copy)
        +required_components
        +initial_grade(assessments)
        +calculate_grade(assessments) int
    }
    class RegularCalculator { WW 20 / PT 50 / EX 30 }
    class SkillsCalculator { WW 20 / PT 60 / EX 20 }
    class TechProCalculator { WW 15 / PT 65 / EX 20 }
    class FieldExposureCalculator { WW 15 / PT 70 / EX 15 }
    class NoExamCalculator {
        +calculate_grade(assessments)  «override»
    }
    class ResearchCalculator { WW 40 / PT 60 }
    class ImmersionCalculator { WW 20 / PT 80 }
    GradeCalculator <|-- RegularCalculator
    GradeCalculator <|-- SkillsCalculator
    GradeCalculator <|-- TechProCalculator
    GradeCalculator <|-- FieldExposureCalculator
    GradeCalculator <|-- NoExamCalculator
    NoExamCalculator <|-- ResearchCalculator
    NoExamCalculator <|-- ImmersionCalculator
    GradeCalculator --> Transmuter : uses

    class TermResult {
        +status : off / blank / ok / error
        +grade
        +errors
    }
    class Subject {
        -_name
        -_calculator
        -_scores
        +term_results
        +final_grade
        +is_complete
        -_evaluate_term(term)
    }
    class SubjectGroup {
        +term_grade(term)
        +final_grade
    }
    Subject --> GradeCalculator : owns one
    Subject --> TermResult : produces 3
    Subject --> Assessment : creates
    SubjectGroup o-- "many" Subject

    class Student {
        -_name
        -_section
        +name (validated)
        +section (validated)
    }
    class GradeBook {
        +from_payload(data)$
        +compute() dict
    }
    GradeBook o-- Student
    GradeBook o-- "many" Subject
    GradeBook --> Transmuter
    GradeBook ..> SubjectGroup : builds

    class PdfReport {
        +build() bytes
    }
    PdfReport --> GradeBook
```

**Inheritance:** `ScoreError` and `ConfigurationError` extend `GradeError`.
`RegularCalculator`, `SkillsCalculator`, `TechProCalculator`,
`FieldExposureCalculator` and `NoExamCalculator` extend `GradeCalculator`;
`ResearchCalculator` and `ImmersionCalculator` extend `NoExamCalculator`.
`AdjustedTransmuter` and `ZeroBasedTransmuter` extend `Transmuter`.
