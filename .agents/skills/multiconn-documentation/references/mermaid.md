# Mermaid diagrams

Use short Mermaid flowcharts for workflows and object relationships. Explain
the same relationship in text so the page works without diagram rendering.

| Visual | Meaning |
| --- | --- |
| Light blue `#8ecae6`, navy border, dark text | Human actions or static inputs. |
| Dark navy `#023047`, light-blue border, white text | Python scripts or automated components. |
| Flag/ribbon | Start or end trigger. |
| Rectangle | Human action or general task. |
| Parallelogram | File or data payload. |
| Hexagon | Automated script or component. |
| Diamond | Decision. |
| Cylinder | Database. |
| Transparent dashed subgraph | Application or phase boundary. |

Label arrows with the object passed or the action performed. Keep node labels
brief. Use shapes and explicit labels as well as color.

```mermaid
flowchart TD
    classDef manual fill:#8ecae6,stroke:#023047,stroke-width:2px,color:#000;
    classDef script fill:#023047,stroke:#8ecae6,stroke-width:2px,color:#fff;
    classDef empty fill:transparent,stroke:#023047,stroke-width:2px,color:#023047;

    Start>Start application]:::empty
    Choose[Choose a project]:::manual
    subgraph App [Application]
        Shell{{Application shell}}:::script
        Script{{Script entry point}}:::script
        Operation{{Model operation}}:::script
        Shell -->|ConnHeader| Script
        Script -->|UnifiedApi| Operation
    end
    Start --> Shell
    Choose --> Shell
    style App fill:transparent,stroke:#023047,stroke-width:3px,stroke-dasharray:8 5
```

Include the class definitions in each diagram. Check text, arrows, and boundary
contrast in the site's light and dark themes. Adapt transparent shapes or line
colors when needed; the fixed navy outline alone may be difficult to see on a
dark background. Configure Mermaid rendering when setting up Material for
MkDocs and verify the rendered result, not only the code fence.
