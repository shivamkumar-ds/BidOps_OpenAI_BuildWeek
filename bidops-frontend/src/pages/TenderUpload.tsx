import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { uploadTender, runAnalysis } from "../api/endpoints";
import { extractErrorMessage } from "../api/client";
import { useToast } from "../context/ToastContext";
import { Button, Card, CardBody, CardHeader, Dropzone, Input } from "../components/kit";

export default function TenderUpload() {
  const [file, setFile] = useState<File | null>(null);
  const [tenderName, setTenderName] = useState("");
  const [organization, setOrganization] = useState("");
  const [closingDate, setClosingDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploadedTenderId, setUploadedTenderId] = useState<string | null>(null);
  const [extracting, setExtracting] = useState(false);
  const { notify } = useToast();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    try {
      const res = await uploadTender(file, {
        tender_name: tenderName || undefined,
        organization: organization || undefined,
        closing_date: closingDate || undefined,
      });
      if (!res.tender_id) {
        notify("error", "Tender uploaded, but the response didn't include a tender_id. Check the /api/v1/tenders/upload response shape.");
        return;
      }
      notify("success", "Tender uploaded. Extract requirements to continue.");
      setUploadedTenderId(res.tender_id);
    } catch (err) {
      notify("error", extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleExtract = async () => {
    if (!uploadedTenderId) return;
    setExtracting(true);
    try {
      const result = await runAnalysis(uploadedTenderId);
      notify("success", `✓ Requirements extracted successfully. ${result.requirements.length} requirements extracted.`);
      navigate(`/tenders/${uploadedTenderId}`);
    } catch (err) {
      notify("error", extractErrorMessage(err));
    } finally {
      setExtracting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Upload Tender</h1>
        <p className="text-sm text-muted-foreground mt-1">
          Upload the tender document — the AI will extract every requirement automatically.
        </p>
      </div>
      <Card>
        <CardHeader title="Tender Details" />
        <CardBody>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="space-y-4">
              <Input label="Tender Name (optional)" value={tenderName} onChange={(e) => setTenderName(e.target.value)} />
              <Input label="Organization (optional)" value={organization} onChange={(e) => setOrganization(e.target.value)} />
              <Input
                label="Closing Date (optional)"
                type="date"
                value={closingDate}
                onChange={(e) => setClosingDate(e.target.value)}
              />
              <Button type="submit" loading={loading} disabled={!file} className="w-full" size="lg">
                Upload Tender
              </Button>
              <div>
                <Button
                  type="button"
                  variant="primary"
                  loading={extracting}
                  disabled={!uploadedTenderId || extracting}
                  onClick={handleExtract}
                  className="w-full"
                  size="lg"
                >
                  {extracting ? "Extracting Requirements..." : "Extract Requirements"}
                </Button>
                {!uploadedTenderId && (
                  <p className="text-xs text-muted-foreground mt-1">Upload a tender first.</p>
                )}
              </div>
            </div>
            <div>
              <Dropzone file={file} onFileSelected={setFile} hint="Tender PDF, up to 50MB" className="h-full min-h-[280px]" />
            </div>
          </form>
        </CardBody>
      </Card>
    </div>
  );
}
