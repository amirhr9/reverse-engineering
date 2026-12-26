package com.openai.androidqa;
import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.widget.*;
public class MainActivity extends Activity {
  public void onCreate(Bundle state) {
    super.onCreate(state);
    LinearLayout layout=new LinearLayout(this);
    layout.setOrientation(LinearLayout.VERTICAL);
    layout.setPadding(24,24,24,24);
    final TextView status=new TextView(this);
    status.setText("Android QA Ready"); status.setTextSize(24);
    final EditText name=new EditText(this);
    name.setHint("Name"); name.setContentDescription("Name input"); name.setSingleLine(true);
    Button verify=new Button(this); verify.setText("Verify");
    verify.setOnClickListener(new View.OnClickListener(){public void onClick(View view){status.setText("Hello "+name.getText().toString());}});
    layout.addView(status); layout.addView(name); layout.addView(verify);
    setContentView(layout);
  }
}
