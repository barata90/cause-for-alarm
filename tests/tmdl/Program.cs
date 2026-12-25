// Reads the Power BI model back with Microsoft's own library, the one that Power BI Desktop uses, and validates it.
//
//   dotnet run --project tests/tmdl -- "powerbi/Cause for Alarm.SemanticModel/definition"

using Microsoft.AnalysisServices.Tabular;

var model = TmdlSerializer.DeserializeDatabaseFromFolder(args[0]).Model;
var result = model.Validate();
foreach (var e in result.Errors) Console.Error.WriteLine(e.Message);
var measures = model.Tables.SelectMany(t => t.Measures).ToList();
foreach (var m in measures.Where(m => string.IsNullOrWhiteSpace(m.Expression) || string.IsNullOrWhiteSpace(m.FormatString)))
{
    Console.Error.WriteLine($"{m.Name} has no expression or no format");
    return 1;
}
Console.WriteLine($"{model.Tables.Count} tables, {model.Relationships.Count} relationships, {measures.Count} measures, {result.Errors.Count} errors");
return result.Errors.Count == 0 ? 0 : 1;
