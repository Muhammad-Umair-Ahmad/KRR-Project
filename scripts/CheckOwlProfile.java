import java.io.File;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.profiles.*;
public class CheckOwlProfile {
 public static void main(String[] args) throws Exception {
  OWLOntologyManager manager=OWLManager.createOWLOntologyManager();
  OWLOntology ontology=manager.loadOntologyFromOntologyDocument(new File(args[0]));
  OWLProfileReport report=new OWL2DLProfile().checkOntology(ontology);
  System.out.println("file="+args[0]);
  System.out.println("classes="+ontology.getClassesInSignature().size());
  System.out.println("individuals="+ontology.getIndividualsInSignature().size());
  System.out.println("owl2_dl_profile="+report.isInProfile());
  System.out.println("violations="+report.getViolations().size());
  for(OWLProfileViolation violation:report.getViolations())System.out.println(violation);
 }
}
