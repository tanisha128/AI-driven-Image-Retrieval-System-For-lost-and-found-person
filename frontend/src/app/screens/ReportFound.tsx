import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';
import { Upload, X, Search, Info, Loader2, CheckCircle, AlertCircle } from 'lucide-react';
import { toast } from 'sonner';
import { reportFoundPerson, type TopMatch } from '../utils/api';

export default function ReportFound() {
  const navigate = useNavigate();
  const [preview, setPreview] = useState<string>('');
  const [submitting, setSubmitting] = useState(false);
  const [results, setResults] = useState<TopMatch[] | null>(null);
  const [formData, setFormData] = useState({
    sighting_age: '',
    sighting_gender: '',
    sighting_date: new Date().toISOString().split('T')[0], // Default to today
    sighting_location_name: '',
    sighting_location_lat: '',
    sighting_location_lon: '',
    file: null as File | null,
  });

  const handleImageUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setFormData({ ...formData, file });
      const reader = new FileReader();
      reader.onloadend = () => {
        setPreview(reader.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

  const runSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!formData.file) {
      toast.error('Please upload a photo first');
      return;
    }
    setSubmitting(true);
    setResults(null);
    const data = new FormData();
    data.append('file', formData.file);
    if (formData.sighting_age)           data.append('sighting_age',          formData.sighting_age);
    if (formData.sighting_gender)        data.append('sighting_gender',       formData.sighting_gender);
    if (formData.sighting_date)          data.append('sighting_date',         formData.sighting_date);
    if (formData.sighting_location_name) data.append('sighting_location_name',formData.sighting_location_name);
    if (formData.sighting_location_lat)  data.append('sighting_location_lat', formData.sighting_location_lat);
    if (formData.sighting_location_lon)  data.append('sighting_location_lon', formData.sighting_location_lon);

    const res = await reportFoundPerson(data);
    setSubmitting(false);

    if (res.success) {
      const top = res.data?.top_matches ?? [];
      setResults(top);
      if (top.length === 0) {
        toast.info('No matches found in the database');
      } else {
        toast.success(`Found ${top.length} potential match(es)!`);
      }
    } else {
      toast.error(res.message || 'Search failed. Please check the photo and try again.');
    }
  };

  const handleSubmit = (e: React.FormEvent) => runSearch(e);

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex-1 ml-64">
        <Header title="Report Found Person" showSearch={false} />

        <main className="p-8">
          <div className="max-w-5xl mx-auto">
            <div className="bg-white rounded-xl p-6 border border-gray-200 shadow-sm">
              <form onSubmit={handleSubmit}>
                {/* Add Context Section */}
                <div className="mb-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">Add Context (Optional - Improves Accuracy)</h3>

                  <div className="grid grid-cols-2 gap-6">
                    {/* Sighting Age */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                        Apparent Age When Spotted
                        <div className="relative group">
                          <Info className="w-4 h-4 text-gray-400 cursor-help" />
                          <div className="absolute left-0 bottom-full mb-2 hidden group-hover:block w-64 p-3 bg-gray-900 text-white text-xs rounded-lg shadow-lg z-10">
                            How old did this person appear to be? This helps match them with missing person records.
                          </div>
                        </div>
                      </label>
                      <input
                        type="range"
                        min="0"
                        max="100"
                        value={formData.sighting_age || 30}
                        onChange={(e) => setFormData({ ...formData, sighting_age: e.target.value })}
                        className="w-full mb-2"
                      />
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={formData.sighting_age}
                        onChange={(e) => setFormData({ ...formData, sighting_age: e.target.value })}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="Enter apparent age"
                      />
                    </div>

                    {/* Sighting Date - NEW FIELD */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2 flex items-center gap-2">
                        Date You Spotted Them
                        <div className="relative group">
                          <Info className="w-4 h-4 text-gray-400 cursor-help" />
                          <div className="absolute left-0 bottom-full mb-2 hidden group-hover:block w-64 p-3 bg-gray-900 text-white text-xs rounded-lg shadow-lg z-10">
                            When you saw this person. Helps us calculate their expected age at that moment to compare against missing person records.
                          </div>
                        </div>
                      </label>
                      <input
                        type="date"
                        value={formData.sighting_date}
                        onChange={(e) => setFormData({ ...formData, sighting_date: e.target.value })}
                        max={new Date().toISOString().split('T')[0]}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 mt-auto"
                      />
                    </div>

                    {/* Sighting Gender */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Apparent Gender
                      </label>
                      <select
                        value={formData.sighting_gender}
                        onChange={(e) => setFormData({ ...formData, sighting_gender: e.target.value })}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                      >
                        <option value="">Select gender</option>
                        <option value="male">Male</option>
                        <option value="female">Female</option>
                        <option value="other">Other</option>
                      </select>
                    </div>

                    {/* Sighting Location Name */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Where Did You See Them?
                      </label>
                      <input
                        type="text"
                        value={formData.sighting_location_name}
                        onChange={(e) => setFormData({ ...formData, sighting_location_name: e.target.value })}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="Location name"
                      />
                    </div>

                    {/* Sighting Latitude */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Latitude
                      </label>
                      <input
                        type="text"
                        value={formData.sighting_location_lat}
                        onChange={(e) => setFormData({ ...formData, sighting_location_lat: e.target.value })}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="e.g. 19.0760"
                      />
                    </div>

                    {/* Sighting Longitude */}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Longitude
                      </label>
                      <input
                        type="text"
                        value={formData.sighting_location_lon}
                        onChange={(e) => setFormData({ ...formData, sighting_location_lon: e.target.value })}
                        className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                        placeholder="e.g. 72.8777"
                      />
                    </div>
                  </div>
                </div>

                {/* Impact Info Box */}
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
                  <h4 className="text-sm font-semibold text-blue-900 mb-2">📊 How Context Improves Match Accuracy</h4>
                  <div className="text-xs text-blue-700 space-y-1">
                    <div>• Photo only: <strong>70% max score</strong></div>
                    <div>• + Apparent age: <strong>80% max score</strong></div>
                    <div>• + Gender: <strong>90% max score</strong></div>
                    <div>• + Location & Date: <strong>100% max score ✓</strong></div>
                  </div>
                </div>

                {/* Photo Upload */}
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Photo <span className="text-red-500">*</span>
                  </label>

                  {!preview ? (
                    <label className="flex flex-col items-center justify-center w-full h-64 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-500 hover:bg-blue-50 transition-colors">
                      <Upload className="w-12 h-12 text-gray-400 mb-4" />
                      <p className="text-sm text-gray-600 mb-1">
                        <span className="text-blue-600 font-medium">Click to upload</span> or drag and drop
                      </p>
                      <p className="text-xs text-gray-500">PNG, JPG up to 10MB</p>
                      <input
                        type="file"
                        className="hidden"
                        accept="image/*"
                        onChange={handleImageUpload}
                        required
                      />
                    </label>
                  ) : (
                    <div className="relative">
                      <img
                        src={preview}
                        alt="Preview"
                        className="w-full h-64 object-cover rounded-lg border border-gray-200"
                      />
                      <button
                        type="button"
                        onClick={() => setPreview('')}
                        className="absolute top-2 right-2 p-2 bg-white rounded-full shadow-md hover:bg-gray-100 transition-colors"
                      >
                        <X className="w-5 h-5 text-gray-600" />
                      </button>
                    </div>
                  )}
                </div>

                {/* Buttons */}
                <div className="flex justify-between">
                  <button
                    type="button"
                    onClick={runSearch}
                    disabled={!preview || submitting}
                    className="px-6 py-3 border border-blue-600 text-blue-600 rounded-lg font-medium hover:bg-blue-50 transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                  >
                    {submitting
                      ? <Loader2 className="w-5 h-5 animate-spin" />
                      : <Search className="w-5 h-5" />}
                    {submitting ? 'Searching…' : 'Run Matching Algorithm'}
                  </button>
                  <div className="flex gap-3">
                    <button
                      type="button"
                      onClick={() => navigate('/dashboard')}
                      className="px-6 py-3 border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50 transition-colors"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={submitting}
                      className="px-6 py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors disabled:opacity-60 disabled:cursor-not-allowed flex items-center gap-2"
                    >
                      {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
                      {submitting ? 'Searching…' : 'Search & Submit'}
                    </button>
                  </div>
                </div>
              </form>

              {/* Results Panel */}
              {results !== null && (
                <div className="mt-8 border-t border-gray-200 pt-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4">
                    {results.length === 0
                      ? '❌ No matches found'
                      : `✅ ${results.length} Potential Match${results.length > 1 ? 'es' : ''} Found`}
                  </h3>
                  <div className="space-y-3">
                    {results.map((match, i) => {
                      const pct = (match.score * 100).toFixed(1);
                      const badgeColor =
                        match.badge_color === 'green'
                          ? 'bg-green-100 text-green-700 border-green-200'
                          : match.badge_color === 'yellow'
                          ? 'bg-yellow-100 text-yellow-700 border-yellow-200'
                          : 'bg-red-100 text-red-700 border-red-200';
                      return (
                        <div key={i} className="flex items-center justify-between p-4 rounded-xl border border-gray-200 bg-gray-50">
                          <div>
                            <div className="text-xs text-gray-500 mb-1">Person ID</div>
                            <div className="font-mono text-sm text-gray-700">{match.person_id}</div>
                          </div>
                          <div className={`px-4 py-2 rounded-full border font-semibold text-sm ${badgeColor}`}>
                            {pct}% — {match.badge_label.replace('_', ' ')}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                  {results.length > 0 && (
                    <button
                      onClick={() => navigate('/matches')}
                      className="mt-4 w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors"
                    >
                      View All Matches →
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
